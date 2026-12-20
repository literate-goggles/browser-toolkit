function pickVoice(language) {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) {
    return null;
  }
  const voices = window.speechSynthesis.getVoices();
  if (!voices.length) return null;
  const requested = language || "en-GB";
  const prefix = requested.split("-")[0].toLowerCase();
  const exact = (voice) => voice.lang.toLowerCase() === requested.toLowerCase();
  const sameLanguage = (voice) =>
    voice.lang.toLowerCase().split("-")[0] === prefix;
  return (
    voices.find(
      (voice) => exact(voice) && /Google|Microsoft|Apple/i.test(voice.name)
    ) ||
    voices.find(exact) ||
    voices.find(
      (voice) =>
        sameLanguage(voice) && /Google|Microsoft|Apple/i.test(voice.name)
    ) ||
    voices.find(sameLanguage) ||
    null
  );
}

export function speakText(text, source) {
  if (
    typeof window === "undefined" ||
    !("speechSynthesis" in window) ||
    !text
  ) {
    return;
  }
  try {
    const language = source?.speechLang || "en-GB";
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = language;
    utter.rate = Number(source?.speechRate) || 0.92;
    utter.pitch = 1;
    const voice = pickVoice(language);
    if (voice) utter.voice = voice;
    window.speechSynthesis.speak(utter);
  } catch (error) {
    console.warn("[speech] synthesis failed", error);
  }
}
