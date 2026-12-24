const CHOICES = [
  ["worth_it", "Worth it"],
  ["maybe", "Maybe"],
  ["not_worth_it", "Not worth it"],
];

export default function Verdict_Buttons({ verdict, onChoose, disabled }) {
  return (
    <div className="verdict" role="group" aria-label="Your verdict">
      {CHOICES.map(([value, label]) => (
        <button
          key={value}
          type="button"
          className={value}
          aria-pressed={verdict === value}
          disabled={disabled}
          onClick={() => onChoose(verdict === value ? "to_mark" : value)}
        >
          {label}
        </button>
      ))}
    </div>
  );
}
