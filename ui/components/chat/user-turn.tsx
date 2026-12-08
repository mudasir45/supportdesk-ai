import { messageClock } from "@/lib/chat-presentation";
import type { ChatTurn } from "@/lib/chat-session";

export function UserTurn({ turn, arrive }: { turn: ChatTurn; arrive: boolean }) {
  const time = messageClock(turn.createdAt);
  return (
    <div className={`flex justify-end ${arrive ? "chat-arrive" : ""}`}>
      <div className="max-w-[min(100%,32rem)]">
        <div className="user-bubble rounded-[1.25rem] rounded-br-md px-4 py-2.5 text-base leading-7 break-words">
          <p className="whitespace-pre-wrap">{turn.content}</p>
        </div>
        {time ? (
          <p className="mt-1.5 text-right text-xs text-muted">
            <time dateTime={turn.createdAt}>{time}</time>
          </p>
        ) : null}
      </div>
    </div>
  );
}
