"""Convert the saved XML page and build a directly openable HTML map."""
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from urllib.request import urlopen, Request

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'Аттракционы Москвы.xht'
PHOTO_BASE = 'https://data.mos.ru/api/v2/odata/MEDIA/showFile?id='


def convert():
    if not SOURCE.exists():
        # The published project is self-contained; the original XML is optional.
        data = json.loads((ROOT / 'Аттракционы Москвы.geojson').read_text(encoding='utf-8'))
        html = (ROOT / 'template.html').read_text(encoding='utf-8')
        embedded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
        (ROOT / 'index.html').write_text(html.replace('__GEOJSON__', embedded), encoding='utf-8')
        print('Built from local GeoJSON:', len(data['features']), 'features')
        return
    root = ET.parse(SOURCE).getroot()
    features = []
    for row in root.iter('features'):
        if row.find('geometry') is None:
            continue
        assert row.findtext('./geometry/type') == 'Point'
        coords = [float(n.text) for n in row.findall('./geometry/coordinates/coordinates')]
        assert len(coords) == 2 and all(math.isfinite(n) for n in coords)
        assert -180 <= coords[0] <= 180 and -90 <= coords[1] <= 90
        props = {n.tag: (n.text or '').strip() for n in row.findall('./properties/attributes/*')}
        for key in ('id', 'global_id'):
            if props.get(key, '').isdigit():
                props[key] = int(props[key])
        props['photo_url'] = PHOTO_BASE + props['photo'] if props.get('photo') else ''
        features.append({'type': 'Feature', 'id': props['global_id'],
                         'geometry': {'type': 'Point', 'coordinates': coords}, 'properties': props})
    assert features, 'No features found'
    xs, ys = zip(*(f['geometry']['coordinates'] for f in features))
    data = {'type': 'FeatureCollection', 'bbox': [min(xs), min(ys), max(xs), max(ys)], 'features': features}
    (ROOT / 'Аттракционы Москвы.geojson').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    html = (ROOT / 'template.html').read_text(encoding='utf-8')
    embedded = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    (ROOT / 'index.html').write_text(html.replace('__GEOJSON__', embedded), encoding='utf-8')
    report = {'features': len(features), 'geometry': 'Point', 'coordinate_order': 'longitude, latitude',
              'crs': 'WGS84 (RFC 7946)', 'bbox': data['bbox'],
              'missing_photos': sum(not f['properties']['photo'] for f in features),
              'missing_addresses': sum(not f['properties']['location'] for f in features),
              'unique_ids': len({f['id'] for f in features}),
              'unique_coordinates': len({tuple(f['geometry']['coordinates']) for f in features})}
    (ROOT / 'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


def download_assets():
    assets = ROOT / 'assets'
    assets.mkdir(exist_ok=True)
    files = {
        'leaflet.js': 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
        'leaflet.css': 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',
        'leaflet.markercluster.js': 'https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js',
        'MarkerCluster.css': 'https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css',
    }
    for name, url in files.items():
        target = assets / name
        if not target.exists():
            with urlopen(url, timeout=40) as response:
                target.write_bytes(response.read())
        print('Asset:', name)
    # Keep the Cyrillic and Latin font subsets local, too.
    css_path = assets / 'comfortaa.css'
    if not css_path.exists():
        import re
        req = Request('https://fonts.googleapis.com/css2?family=Comfortaa:wght@400;500;600;700&display=swap',
                      headers={'User-Agent': 'Mozilla/5.0'})
        css = urlopen(req, timeout=40).read().decode()
        for i, url in enumerate(dict.fromkeys(re.findall(r'url\((https://[^)]+)\)', css))):
            name = f'comfortaa-{i}.woff2'
            (assets / name).write_bytes(urlopen(url, timeout=40).read())
            css = css.replace(url, name)
        css_path.write_text(css, encoding='utf-8')


if __name__ == '__main__':
    convert()
    download_assets()
