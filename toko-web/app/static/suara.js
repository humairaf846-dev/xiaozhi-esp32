// The guide robot's voice, using the browser's own Indonesian text-to-speech (no server, no cost).
const Suara = (() => {
  const tts = window.speechSynthesis;
  let giliran = 0;  // raised on every start/stop, so callbacks of cancelled speech are ignored

  function cariSuara() {
    const semua = tts.getVoices();
    const bahasa = (kode) => semua.find((v) => v.lang.toLowerCase().replace("_", "-").startsWith(kode));
    return { semua, suara: bahasa("id") || bahasa("in-") || bahasa("ms") };
  }
  if (tts) tts.getVoices();  // browsers load the list in the background after the first call

  function berhenti() {
    giliran++;
    if (tts) tts.cancel();
    document.body.classList.remove("robot-bicara");
  }

  // Returns false when it cannot speak; calls selesai() once everything was spoken. Must be started by a tap: browsers block sound before that.
  function bicara(teks, selesai) {
    berhenti();
    if (!tts) return false;
    const { semua, suara } = cariSuara();
    if (semua.length && !suara) return false;  // an English voice reading Indonesian is worse than silence
    const ini = giliran;
    const kalimat = teks.match(/[^.!?]+[.!?]*/g).map((k) => k.trim()).filter(Boolean);  // Chrome cuts long speech
    kalimat.forEach((k, i) => {
      const u = new SpeechSynthesisUtterance(k);
      u.lang = "id-ID";
      if (suara) u.voice = suara;
      u.onstart = () => { if (ini === giliran) document.body.classList.add("robot-bicara"); };
      u.onerror = () => { if (ini === giliran) berhenti(); };
      u.onend = () => {
        if (ini !== giliran || i < kalimat.length - 1) return;
        document.body.classList.remove("robot-bicara");
        if (selesai) selesai();
      };
      tts.speak(u);
    });
    return true;
  }

  // iPhones only allow speech later on if something was "spoken" during the tap itself.
  function siapkan() {
    if (!tts) return;
    const u = new SpeechSynthesisUtterance(" ");
    u.volume = 0;
    tts.speak(u);
  }

  window.addEventListener("pagehide", berhenti);
  return { ada: !!tts, bicara, berhenti, siapkan };
})();
