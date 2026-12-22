"use client";

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

// Browsers do not agree on this feature yet, so TypeScript does not describe it.
type Heard = { results: ArrayLike<ArrayLike<{ transcript: string }>> };
type Recognition = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((event: Heard) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
};
type SpeechWindow = { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition };

const engine = () => {
  const { SpeechRecognition, webkitSpeechRecognition } = window as unknown as SpeechWindow;
  return SpeechRecognition ?? webkitSpeechRecognition;
};
const never = () => () => undefined;
const useSupported = (check: () => boolean) => useSyncExternalStore(never, check, () => false);

export type VoiceLanguage = "en-IN" | "hi-IN";

const PROBLEMS: Record<string, string> = {
  "not-allowed": "Your browser is blocking the microphone. Allow it for this site, or type instead.",
  "service-not-allowed": "Your browser is blocking speech. Allow it for this site, or type instead.",
  "no-speech": "I didn't hear anything. Try again.",
  "audio-capture": "No microphone was found.",
  network: "Speech needs an internet connection. You can type instead.",
};

/** Turns speech into text for the message box. It never sends anything by itself. */
export function useListening(onText: (text: string) => void) {
  const supported = useSupported(() => Boolean(engine()));
  const [listening, setListening] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const active = useRef<Recognition | null>(null);
  const report = useRef(onText);
  useEffect(() => {
    report.current = onText;
  }, [onText]);
  useEffect(() => () => active.current?.abort(), []);

  const start = useCallback((lang: VoiceLanguage) => {
    const Engine = engine();
    if (!Engine || active.current) return;
    const recognition = new Engine();
    Object.assign(recognition, { lang, interimResults: true, continuous: false });
    recognition.onresult = ({ results }) =>
      report.current(
        Array.from(results, (result) => result[0].transcript)
          .join(" ")
          .replace(/\s+/g, " ")
          .trim(),
      );
    recognition.onerror = ({ error }) => {
      if (error !== "aborted") setProblem(PROBLEMS[error] ?? "Speech stopped working. You can type instead.");
    };
    recognition.onend = () => {
      active.current = null;
      setListening(false);
    };
    setProblem(null);
    try {
      recognition.start();
      active.current = recognition;
      setListening(true);
    } catch {
      setProblem("Speech stopped working. You can type instead.");
    }
  }, []);
  const stop = useCallback(() => active.current?.stop(), []);
  return { supported, listening, problem, start, stop };
}

const HINDI = /[\u0900-\u097f]/;
const spoken = (text: string) => text.replaceAll("**", "").replace(/^\s*[-*] +/gm, "");

/** Reads replies aloud, using the voices already in the browser or device. */
export function useSpeaking() {
  const supported = useSupported(() => "speechSynthesis" in window);
  const hush = useCallback(() => {
    if ("speechSynthesis" in window) speechSynthesis.cancel();
  }, []);
  const say = useCallback(
    (text: string) => {
      hush();
      if (!text.trim() || !("speechSynthesis" in window)) return;
      const speech = new SpeechSynthesisUtterance(spoken(text));
      speech.lang = HINDI.test(text) ? "hi-IN" : "en-IN";
      speechSynthesis.speak(speech);
    },
    [hush],
  );
  useEffect(() => hush, [hush]);
  return { supported, say, hush };
}
