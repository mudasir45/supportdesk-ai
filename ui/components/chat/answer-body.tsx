import { Fragment, type ReactNode } from "react";

const inlinePattern =
  /(`[^`\n]+`)|(\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))|(\*\*([^*]+)\*\*)|(\*([^*]+)\*)|(\[(\d{1,2})\](?!\())/g;

function renderInline(
  line: string,
  sourceCount: number,
  onCite: (index: number) => void,
  keyPrefix: string,
): ReactNode[] {
  const nodes: ReactNode[] = [];
  const pattern = new RegExp(inlinePattern.source, "g");
  let last = 0;
  let count = 0;
  let match: RegExpExecArray | null;
  while ((match = pattern.exec(line))) {
    if (match.index > last) {
      nodes.push(line.slice(last, match.index));
    }
    const key = `${keyPrefix}-${count}`;
    count += 1;
    if (match[1]) {
      nodes.push(
        <code key={key} className="rounded bg-paper px-1 py-0.5 font-mono text-[0.92em]">
          {match[1].slice(1, -1)}
        </code>,
      );
    } else if (match[2]) {
      nodes.push(
        <a
          key={key}
          href={match[4]}
          target="_blank"
          rel="noreferrer noopener"
          className="text-accent underline underline-offset-2"
        >
          {match[3]}
        </a>,
      );
    } else if (match[5]) {
      nodes.push(
        <strong key={key} className="font-semibold">
          {match[6]}
        </strong>,
      );
    } else if (match[7]) {
      nodes.push(<em key={key}>{match[8]}</em>);
    } else if (match[9]) {
      const index = Number(match[10]);
      if (index >= 1 && index <= sourceCount) {
        nodes.push(
          <button
            key={key}
            type="button"
            className="cite-chip mx-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded-full px-1 align-baseline text-[11px] font-semibold"
            onClick={() => onCite(index)}
            aria-label={`Show source ${index}`}
          >
            {index}
          </button>,
        );
      } else {
        nodes.push(match[9]);
      }
    }
    last = match.index + match[0].length;
  }
  if (last < line.length) nodes.push(line.slice(last));
  return nodes;
}

function Paragraph({
  text,
  sourceCount,
  onCite,
  emphasis = false,
  trailing = null,
}: {
  text: string;
  sourceCount: number;
  onCite: (index: number) => void;
  emphasis?: boolean;
  trailing?: ReactNode;
}) {
  const lines = text.split("\n");
  return (
    <p className={emphasis ? "font-semibold" : undefined}>
      {lines.map((line, index) => (
        <Fragment key={index}>
          {index > 0 ? <br /> : null}
          {renderInline(line, sourceCount, onCite, `${index}`)}
        </Fragment>
      ))}
      {trailing}
    </p>
  );
}

function TextBlocks({
  text,
  sourceCount,
  onCite,
  trailing = null,
}: {
  text: string;
  sourceCount: number;
  onCite: (index: number) => void;
  trailing?: ReactNode;
}) {
  const blocks: ReactNode[] = [];
  let paragraph: string[] = [];
  let list: { ordered: boolean; items: string[] } | null = null;
  let placed = false;

  function flushParagraph(withCaret = false) {
    if (paragraph.length === 0) return;
    const value = paragraph.join("\n");
    paragraph = [];
    const heading = !value.includes("\n") && /^#{1,3}\s+\S/.test(value);
    if (withCaret) placed = true;
    blocks.push(
      <Paragraph
        key={`p-${blocks.length}`}
        text={heading ? value.replace(/^#{1,3}\s+/, "") : value}
        sourceCount={sourceCount}
        onCite={onCite}
        emphasis={heading}
        trailing={withCaret ? trailing : null}
      />,
    );
  }

  function flushList(withCaret = false) {
    if (!list) return;
    const current = list;
    list = null;
    if (withCaret) placed = true;
    const Tag = current.ordered ? "ol" : "ul";
    blocks.push(
      <Tag
        key={`l-${blocks.length}`}
        className={current.ordered ? "list-decimal space-y-1 pl-5" : "list-disc space-y-1 pl-5"}
      >
        {current.items.map((item, index) => (
          <li key={index}>
            {renderInline(item, sourceCount, onCite, `li-${index}`)}
            {withCaret && index === current.items.length - 1 ? trailing : null}
          </li>
        ))}
      </Tag>,
    );
  }

  for (const line of text.split("\n")) {
    const bullet = /^[-*]\s+(.+)$/.exec(line);
    const ordered = /^\d+[.)]\s+(.+)$/.exec(line);
    if (bullet || ordered) {
      flushParagraph();
      const item = (bullet ?? ordered)?.[1] ?? "";
      const isOrdered = Boolean(ordered);
      if (!list || list.ordered !== isOrdered) {
        flushList();
        list = { ordered: isOrdered, items: [item] };
      } else {
        list.items.push(item);
      }
      continue;
    }
    if (line.trim().length === 0) {
      flushParagraph();
      flushList();
      continue;
    }
    flushList();
    paragraph.push(line);
  }
  if (paragraph.length > 0) {
    flushParagraph(true);
    flushList();
  } else if (list) {
    flushList(true);
  }
  if (trailing && !placed) {
    blocks.push(<span key="caret">{trailing}</span>);
  }
  return <>{blocks}</>;
}

function fenceBody(value: string): string {
  const newline = value.indexOf("\n");
  if (newline <= 0) return value.replace(/\n$/, "");
  const first = value.slice(0, newline);
  const body = /^[A-Za-z0-9_+-]{1,16}$/.test(first) ? value.slice(newline + 1) : value;
  return body.replace(/\n$/, "");
}

export function AnswerBody({
  text,
  sourceCount,
  onCite,
  caret = null,
}: {
  text: string;
  sourceCount: number;
  onCite: (index: number) => void;
  caret?: ReactNode;
}) {
  const parts = text.replace(/\r\n/g, "\n").split("```");
  let caretUsed = false;
  return (
    <div className="answer-copy space-y-3 text-base leading-7 break-words">
      {parts.map((part, index) => {
        const code = index % 2 === 1;
        const last = index === parts.length - 1;
        if (code) {
          return (
            <pre key={index} className="overflow-x-auto rounded-xl bg-ink px-3 py-2 text-sm text-paper">
              <code className="font-mono">
                {fenceBody(part)}
                {last ? caret : null}
              </code>
            </pre>
          );
        }
        if (part.trim().length === 0) return null;
        const ownsCaret = Boolean(caret) && !caretUsed && last;
        if (ownsCaret) caretUsed = true;
        return (
          <TextBlocks
            key={index}
            text={part}
            sourceCount={sourceCount}
            onCite={onCite}
            trailing={ownsCaret ? caret : null}
          />
        );
      })}
    </div>
  );
}
