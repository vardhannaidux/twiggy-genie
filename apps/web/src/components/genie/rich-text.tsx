import type { ReactNode } from "react";

/**
 * Shows Genie's text with bold and simple lists only. It builds React text nodes,
 * so HTML inside a dish or restaurant name stays visible as plain characters.
 */
export function RichText({ text }: { text: string }) {
  const blocks: ReactNode[] = [];
  let list: string[] = [];
  const flush = () => {
    if (!list.length) return;
    blocks.push(
      <ul key={blocks.length} className="list-disc space-y-0.5 pl-5 marker:text-silver">
        {list.map((item, index) => (
          <li key={index}>{bold(item)}</li>
        ))}
      </ul>,
    );
    list = [];
  };
  for (const line of text.split("\n")) {
    const item = /^\s*[-*] +(.*)$/.exec(line);
    if (item) {
      list.push(item[1]);
      continue;
    }
    flush();
    if (line.trim()) blocks.push(<p key={blocks.length}>{bold(line)}</p>);
  }
  flush();
  return <div className="space-y-2 break-words">{blocks}</div>;
}

const bold = (line: string) =>
  line.split(/\*\*(.+?)\*\*/g).map((part, index) => (index % 2 ? <strong key={index}>{part}</strong> : part));
