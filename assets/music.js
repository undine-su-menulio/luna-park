'use strict';
(() => {
  const audio = document.getElementById('music-audio');
  const play = document.getElementById('music-play');
  const volume = document.getElementById('music-volume');
  const value = document.getElementById('music-volume-value');
  const status = document.getElementById('music-status');
  let wantsMusic = true;
  let waitingForGesture = false;
  let request = 0;
  audio.volume = Number(volume.value) / 100;

  function removeGestureListeners() {
    document.removeEventListener('pointerdown', firstGesture);
    document.removeEventListener('keydown', firstGesture);
  }

  function firstGesture(event) {
    // Music controls have their own actions; in particular, Off must never start playback.
    if (event.target.closest('.music') || (event.type === 'keydown' && !['Enter', ' '].includes(event.key))) return;
    if (wantsMusic && waitingForGesture) start();
  }

  async function start() {
    const currentRequest = ++request;
    wantsMusic = true;
    try {
      await audio.play();
      if (currentRequest !== request) return;
      waitingForGesture = false;
      removeGestureListeners();
    } catch (error) {
      if (currentRequest !== request || !wantsMusic) return;
      if (error.name === 'NotAllowedError') {
        waitingForGesture = true;
        status.textContent = 'Нажмите на карту или ▶, чтобы заиграла музыка.';
        document.addEventListener('pointerdown', firstGesture);
        document.addEventListener('keydown', firstGesture);
      } else if (error.name !== 'AbortError') {
        status.textContent = 'Музыка недоступна. Попробуйте включить её ещё раз.';
      }
    }
  }

  function updateButton() {
    const playing = !audio.paused;
    play.textContent = playing ? 'Выключить Ⅱ' : 'Включить ▶';
    play.setAttribute('aria-pressed', String(playing));
    play.setAttribute('aria-label', playing ? 'Выключить музыку' : 'Включить музыку');
    play.title = playing ? 'Выключить музыку' : 'Включить музыку';
  }

  play.addEventListener('click', () => {
    if (audio.paused) {
      start();
      return;
    }
    ++request;
    wantsMusic = false;
    waitingForGesture = false;
    removeGestureListeners();
    audio.pause();
    updateButton();
    status.textContent = 'Музыка на паузе';
  });
  volume.addEventListener('input', () => {
    audio.volume = Number(volume.value) / 100;
    value.textContent = volume.value + '%';
  });
  audio.addEventListener('playing', () => {
    updateButton();
    status.textContent = 'Сейчас играет · Луна-парк';
  });
  audio.addEventListener('pause', updateButton);
  audio.addEventListener('error', () => {
    waitingForGesture = false;
    removeGestureListeners();
    updateButton();
    status.textContent = 'Не удалось загрузить песню. Проверьте файл assets/luna-park.m4a.';
  });
  start();
})();
