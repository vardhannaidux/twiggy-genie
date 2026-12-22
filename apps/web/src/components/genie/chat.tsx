"use client";

import { ArrowUp, RotateCcw } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";

import { useSession } from "@/components/account/session";
import { Bowl } from "@/components/food/bowl";
import { Mark } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { DIETS, rupees } from "@/lib/format";
import type { Profile } from "@/lib/types";

import { RichText } from "./rich-text";
import { ToolCall } from "./tool-call";
import { useGenie, type ChatMessage } from "./use-genie";

const IDEAS = ["Spicy biryani under ₹400", "A light dinner in 40 minutes", "Paneer for two people", "Something sweet"];

export function Chat() {
  const { me } = useSession();
  const { messages, busy, restoring, send, startOver } = useGenie();
  const end = useRef<HTMLDivElement>(null);
  const pinned = useRef(true);
  const lastTop = useRef(0);

  useEffect(() => {
    // Follow the answer, unless the reader has scrolled up to look at something.
    if (pinned.current) end.current?.scrollIntoView({ block: "end" });
  }, [messages]);

  return (
    <section className="flex min-w-0 flex-1 flex-col" aria-label="Chat with Genie">
      <div
        className="flex-1 overflow-y-auto overscroll-contain"
        onScroll={({ currentTarget: box }) => {
          // Only moving up means the reader left. A long reply also creates distance from the end.
          if (box.scrollTop < lastTop.current - 4) pinned.current = false;
          if (box.scrollHeight - box.scrollTop - box.clientHeight < 40) pinned.current = true;
          lastTop.current = box.scrollTop;
        }}
      >
        <div className="mx-auto w-full max-w-2xl px-4 py-6 sm:px-6" role="log" aria-busy={busy}>
          {messages.length === 0 && !restoring && <Welcome profile={me?.profile} onPick={send} />}
          <ol className="space-y-6">
            {messages.map((message, index) => (
              <li key={index}>
                <Message message={message} waiting={busy && index === messages.length - 1} />
              </li>
            ))}
          </ol>
          <div ref={end} className="h-2" />
        </div>
      </div>
      <Composer
        busy={busy || restoring}
        onSend={(text) => {
          pinned.current = true;
          void send(text);
        }}
        onStartOver={messages.length ? startOver : undefined}
      />
    </section>
  );
}

function Welcome({ profile, onPick }: { profile?: Profile; onPick: (text: string) => void }) {
  return (
    <div className="pt-[3dvh] pb-8">
      <Bowl eager sizes="(min-width: 40rem) 13rem, 9rem" className="settle-in -ml-2 mb-6 size-36 sm:size-52" />
      <h1 className="display text-4xl sm:text-5xl">What are you hungry for?</h1>
      {profile && (
        <p className="mt-4 max-w-md text-muted-foreground">
          Genie already knows you&apos;re{" "}
          {profile.diet === "nonveg" ? "happy to eat everything" : DIETS[profile.diet].label.toLowerCase()}
          {profile.allergens.length ? `, avoid ${profile.allergens.join(", ").replaceAll("_", " ")}` : ""}
          {profile.budget ? `, and like to stay under ${rupees(profile.budget)}` : ""}.
        </p>
      )}
      <ul className="mt-7 flex flex-wrap gap-2">
        {IDEAS.map((idea) => (
          <li key={idea}>
            <Button variant="outline" onClick={() => onPick(idea)}>
              {idea}
            </Button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Message({ message, waiting }: { message: ChatMessage; waiting: boolean }) {
  if (message.role === "user") {
    return (
      <p
        className="ml-auto w-fit max-w-[85%] animate-in duration-300 fade-in-0 slide-in-from-bottom-2 rounded-xl rounded-br-sm bg-secondary px-4 py-2.5 break-words whitespace-pre-wrap"
        data-testid="user-message"
      >
        {message.text}
      </p>
    );
  }
  const last = message.parts.at(-1);
  const thinking = waiting && !(last?.kind === "tool" && last.state === "running") && last?.kind !== "text";
  return (
    <div className="space-y-3" data-testid="genie-message" data-done={!waiting}>
      {message.parts.map((part, index) =>
        part.kind === "text" ? <RichText key={index} text={part.text} /> : <ToolCall key={index} run={part} />,
      )}
      {thinking && (
        <p className="flex items-center gap-2.5 text-muted-foreground" role="status">
          <Mark className="steaming size-7 text-silver" /> Genie is thinking
        </p>
      )}
      {message.error && (
        <p className="text-destructive" role="alert">
          {message.error}
        </p>
      )}
    </div>
  );
}

function Composer({
  busy,
  onSend,
  onStartOver,
}: {
  busy: boolean;
  onSend: (text: string) => void;
  onStartOver?: () => void;
}) {
  const [text, setText] = useState("");
  const submit = (event?: FormEvent) => {
    event?.preventDefault();
    const message = text.trim();
    if (!message || busy) return;
    onSend(message);
    setText("");
  };
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit();
    }
  };
  return (
    <form onSubmit={submit} className="border-t bg-background px-4 pt-3 pb-2 sm:px-6">
      <div className="mx-auto flex max-w-2xl items-end gap-2">
        {onStartOver && (
          <Button
            type="button"
            variant="ghost"
            size="icon-lg"
            onClick={onStartOver}
            disabled={busy}
            aria-label="New chat"
            title="New chat"
          >
            <RotateCcw />
          </Button>
        )}
        <textarea
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKeyDown}
          rows={1}
          maxLength={1000}
          aria-label="Message Genie"
          placeholder="Name a dish, a mood or a price"
          className="field-sizing-content max-h-36 min-h-12 flex-1 resize-none rounded-lg border border-input bg-card px-4 py-[0.6875rem] outline-none placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/40"
        />
        <Button type="submit" size="icon-lg" disabled={busy || !text.trim()} aria-label="Send">
          <ArrowUp className="size-5" />
        </Button>
      </div>
      <p className="mx-auto mt-2 max-w-2xl text-xs text-muted-foreground [@media(max-height:36rem)]:hidden">
        Nothing is ordered until you confirm. Dish pictures are illustrations.
      </p>
    </form>
  );
}
