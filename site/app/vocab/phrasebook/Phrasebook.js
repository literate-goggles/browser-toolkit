"use client";

import { useEffect, useState } from "react";
import { speakText } from "@/lib/speech";
import FrenchGloss from "@/components/FrenchGloss";
import { levels } from "./phrases";
import styles from "./phrasebook.module.css";

const frenchVoice = { speechLang: "fr-FR", speechRate: 0.85 };

export default function Phrasebook() {
  const [speechSupported, setSpeechSupported] = useState(false);

  useEffect(() => {
    if ("speechSynthesis" in window && "SpeechSynthesisUtterance" in window) {
      window.speechSynthesis.getVoices();
      setSpeechSupported(true);
    }
  }, []);

  return (
    <>
      <nav className={styles.levelNav} aria-label="Phrasebook levels">
        {levels.map(({ level, title }) => (
          <a className="tool-card" href={`#${level.toLowerCase()}`} key={level}>
            <span className="tool-title">{level}</span>
            <span className="tool-description">{title}</span>
          </a>
        ))}
      </nav>
      {levels.map(({ level, title, topics }) => (
        <section
          aria-labelledby={level.toLowerCase()}
          className={styles.level}
          key={level}
        >
          <h2 id={level.toLowerCase()} tabIndex={-1}>
            {level} · {title}
          </h2>
          <div className={styles.topics}>
            {topics.map(({ title: topic, phrases }) => (
              <div className={styles.topic} key={topic}>
                <h3>{topic}</h3>
                <ul>
                  {phrases.map(([french, russian, words]) => (
                    <li className={styles.phrase} key={french}>
                      <div>
                        <p className={styles.french} lang="fr">
                          {french}
                        </p>
                        <p className={styles.translation} lang="ru">
                          {russian}
                        </p>
                        <details>
                          <summary>Word by word</summary>
                          <FrenchGloss words={words} />
                        </details>
                      </div>
                      {speechSupported && (
                        <button
                          className={styles.listen}
                          type="button"
                          aria-label={`Listen to "${french}"`}
                          onClick={() => speakText(french, frenchVoice)}
                        >
                          Listen
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      ))}
    </>
  );
}
