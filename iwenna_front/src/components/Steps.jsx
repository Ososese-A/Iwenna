/** The path from first contact to a customer, with the current step marked. */
export default function Steps({ names, current }) {
  return (
    <ol className="path" aria-label="Your progress">
      {names.map((name, index) => (
        <li
          key={name}
          className={index < current ? "done" : undefined}
          aria-current={index === current ? "step" : undefined}
        >
          {name}
        </li>
      ))}
    </ol>
  );
}
