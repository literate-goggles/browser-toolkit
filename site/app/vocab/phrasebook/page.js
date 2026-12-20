import Link from "next/link";
import Phrasebook from "./Phrasebook";
import styles from "./phrasebook.module.css";

export const metadata = {
  title: "French phrasebook A0–A2 · daily.chebakov.me",
  description:
    "Everyday French phrases with Russian translations and pronunciation.",
};

export default function PhrasebookPage() {
  return (
    <div className="page-shell">
      <main className={`page-main ${styles.main}`}>
        <Link className="back-link" href="/vocab/">
          ← Vocabulary quiz
        </Link>
        <header className={styles.header}>
          <h1 className="site-title">French phrasebook</h1>
          <p className="site-subtitle">A0–A2 · French → Russian</p>
        </header>
        <Phrasebook />
      </main>
    </div>
  );
}
