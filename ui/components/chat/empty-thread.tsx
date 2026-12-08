export function EmptyThread({
  businessName,
  blurb,
  prompts,
  onPrompt,
}: {
  businessName: string;
  blurb: string;
  prompts: string[];
  onPrompt: (prompt: string) => void;
}) {
  return (
    <div className="mx-auto flex w-full max-w-xl flex-col justify-center py-8">
      <h2 className="font-display text-[2rem] leading-tight font-medium tracking-[-0.02em] text-balance">
        Ask {businessName}
      </h2>
      <p className="mt-3 max-w-[62ch] text-[15px] leading-7 text-muted">{blurb}</p>
      {prompts.length > 0 ? (
        <ul className="mt-8 flex flex-col gap-2">
          {prompts.map((prompt) => (
            <li key={prompt}>
              <button
                type="button"
                onClick={() => onPrompt(prompt)}
                className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-left text-[15px] leading-6 text-ink transition-colors hover:border-accent"
              >
                {prompt}
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
