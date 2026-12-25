export default function FrenchGloss({ words }) {
  return (
    <dl className="french-gloss" aria-label="Word by word">
      {words.map(([french, russian], index) => (
        <div key={index}>
          <dt lang="fr">{french}</dt>
          <dd lang="ru">{russian}</dd>
        </div>
      ))}
    </dl>
  );
}
