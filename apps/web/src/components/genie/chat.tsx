"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowUp, History, Mic, RotateCcw, Square, Volume2, VolumeOff } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";

import { useSession } from "@/components/account/session";
import { Bowl } from "@/components/food/bowl";
import { Mark } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { DIETS, rupees } from "@/lib/format";
import type { Profile } from "@/lib/types";
import { cn } from "@/lib/utils";

import { MealPicks } from "./meal-picks";
import { OrderCard } from "./order-card";
import { RichText } from "./rich-text";
import { ToolCall } from "./tool-call";
import { useGenie, type ChatMessage } from "./use-genie";
import { useListening, useSpeaking, type VoiceLanguage } from "./use-voice";

const IDEAS = [
  "Spicy biryani under ₹400",
  "Something light in 40 minutes",
  "Kuch teekha, ₹300 ke andar, mungfali nahi",
  "Something sweet",
];

export function Chat() {
  const { me } = useSession();
  const speaking = useSpeaking();
  const [aloud, setAloud] = useState(false);
  const { messages, busy, restoring, send, startOver } = useGenie();
  const end = useRef<HTMLDivElement>(null);
  const pinned = useRef(true);
  const lastTop = useRef(0);

  const wasBusy = useRef(false);
  const { say, hush } = speaking;
  useEffect(() => {
    // Read an answer once, when it is complete.
    const last = messages.at(-1);
    if (wasBusy.current && !busy && aloud && last?.role === "genie") {
      say(last.error ?? last.parts.map((part) => (part.kind === "text" ? part.text : "")).join("\n"));
    }
    wasBusy.current = busy;
  }, [busy, aloud, messages, say]);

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
        aloud={speaking.supported ? aloud : null}
        onAloud={(on) => {
          setAloud(on);
          if (!on) hush();
        }}
        hush={hush}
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
  const { token } = useSession();
  // Only a shortcut, so a failure here is not worth a message.
  const { data: usual } = useQuery({
    queryKey: ["usual"],
    queryFn: () => api.usual(token!),
    enabled: Boolean(token),
    staleTime: 0,
  });
  return (
    <div className="pt-[3dvh] pb-8">
      <Bowl eager sizes="(min-width: 40rem) 13rem, 9rem" className="settle-in -ml-2 mb-4 size-28 sm:mb-6 sm:size-44" />
      <h1 className="display text-4xl sm:text-5xl">What are you hungry for?</h1>
      {profile && (
        <p className="mt-4 max-w-md text-muted-foreground">
          Genie already knows you&apos;re{" "}
          {profile.diet === "nonveg" ? "happy to eat everything" : DIETS[profile.diet].label.toLowerCase()}
          {profile.allergens.length ? `, avoid ${profile.allergens.join(", ").replaceAll("_", " ")}` : ""}
          {profile.budget ? `, and like to stay under ${rupees(profile.budget)}` : ""}.
        </p>
      )}
      {profile && <MealPicks profile={profile} onPick={onPick} />}
      <ul className="mt-6 flex flex-wrap gap-2">
        {usual?.[0] && (
          <li>
            <Button className="max-w-full" onClick={() => onPick("My usual")}>
              <History aria-hidden /> <span className="truncate">My usual: {usual[0].dish.name}</span>
            </Button>
          </li>
        )}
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
  const thinking =
    waiting && !(last?.kind === "tool" && last.state === "running") && last?.kind !== "text" && last?.kind !== "order";
  return (
    <div className="space-y-3" data-testid="genie-message" data-done={!waiting}>
      {message.parts.map((part, index) =>
        part.kind === "text" ? (
          <RichText key={index} text={part.text} />
        ) : part.kind === "order" ? (
          <OrderCard key={index} initial={part.order} />
        ) : (
          <ToolCall key={index} run={part} />
        ),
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
  aloud,
  onAloud,
  hush,
}: {
  busy: boolean;
  /** null when the browser cannot speak. */
  aloud: boolean | null;
  onAloud: (on: boolean) => void;
  hush: () => void;
  onSend: (text: string) => void;
  onStartOver?: () => void;
}) {
  const [text, setText] = useState("");
  const [language, setLanguage] = useState<VoiceLanguage>("en-IN");
  // Speech lands in the box, so a misheard allergy can be corrected before it is sent.
  const typed = useRef("");
  const voice = useListening((heard) => setText([typed.current, heard].filter(Boolean).join(" ").slice(0, 1000)));
  const submit = (event?: FormEvent) => {
    event?.preventDefault();
    const message = text.trim();
    if (!message || busy) return;
    voice.stop();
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
        {voice.supported && (
          <Button
            type="button"
            variant={voice.listening ? "default" : "outline"}
            size="icon-lg"
            className={cn(voice.listening && "listening")}
            aria-label={voice.listening ? "Stop listening" : "Speak"}
            onClick={() => {
              if (voice.listening) return voice.stop();
              hush();
              typed.current = text.trim();
              voice.start(language);
            }}
          >
            {voice.listening ? <Square className="size-4 fill-current" /> : <Mic className="size-5" />}
          </Button>
        )}
        <Button type="submit" size="icon-lg" disabled={busy || !text.trim()} aria-label="Send">
          <ArrowUp className="size-5" />
        </Button>
      </div>
      <div className="mx-auto mt-1 flex min-h-8 max-w-2xl items-center justify-between gap-3 text-xs text-muted-foreground [@media(max-height:36rem)]:hidden">
        <p role={voice.problem ? "alert" : undefined} className={cn(voice.problem && "text-destructive")}>
          {voice.problem ??
            (voice.listening
              ? "Listening. Your browser may use an online service to turn speech into text."
              : "Nothing is ordered until you confirm. Dish pictures are illustrations.")}
        </p>
        <div className="flex shrink-0 items-center">
          {voice.supported && (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-8 px-2 text-xs"
              disabled={voice.listening}
              aria-label={`Speaking language: ${language === "en-IN" ? "English" : "Hindi"}. Change`}
              onClick={() => setLanguage(language === "en-IN" ? "hi-IN" : "en-IN")}
            >
              {language === "en-IN" ? "English" : "हिन्दी"}
            </Button>
          )}
          {aloud !== null && (
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-8"
              aria-pressed={aloud}
              aria-label="Read replies aloud"
              title="Read replies aloud"
              onClick={() => onAloud(!aloud)}
            >
              {aloud ? <Volume2 className="text-saffron" /> : <VolumeOff />}
            </Button>
          )}
        </div>
      </div>
    </form>
  );
}
