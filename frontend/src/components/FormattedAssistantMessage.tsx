function renderInlineMarkdown(text: string) {
  return text
    .split(/(\*\*[^*]+\*\*)/g)
    .filter(Boolean)
    .map((part, index) =>
      part.startsWith("**") && part.endsWith("**") ? (
        <strong key={`${part}-${index}`} className="font-semibold">
          {part.slice(2, -2)}
        </strong>
      ) : (
        <span key={`${part}-${index}`}>{part}</span>
      ),
    );
}

export function FormattedAssistantMessage({ content }: { content: string }) {
  const lines = content.split(/\r?\n/);
  const elements: JSX.Element[] = [];
  let bullets: string[] = [];

  const flushBullets = () => {
    if (!bullets.length) {
      return;
    }
    elements.push(
      <ul key={`bullets-${elements.length}`} className="space-y-2 pl-5">
        {bullets.map((item, index) => (
          <li key={`${item}-${index}`} className="list-disc marker:text-coral">
            {renderInlineMarkdown(item)}
          </li>
        ))}
      </ul>,
    );
    bullets = [];
  };

  lines.forEach((line) => {
    const trimmed = line.trim();
    if (!trimmed) {
      flushBullets();
      return;
    }

    const bulletMatch = trimmed.match(/^[-*]\s+(.+)/);
    if (bulletMatch) {
      bullets.push(bulletMatch[1]);
      return;
    }

    flushBullets();

    const sectionMatch = trimmed.match(/^(\d+\.)\s+(.*)/);
    if (sectionMatch) {
      elements.push(
        <div key={`section-${elements.length}`} className="rounded-2xl bg-sand/70 p-3">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-coral">{sectionMatch[1]}</p>
          <p className="mt-1 text-sm leading-7 text-slate">{renderInlineMarkdown(sectionMatch[2])}</p>
        </div>,
      );
      return;
    }

    elements.push(
      <p key={`paragraph-${elements.length}`} className="text-sm leading-7 text-slate">
        {renderInlineMarkdown(trimmed)}
      </p>,
    );
  });

  flushBullets();
  return <div className="space-y-3">{elements}</div>;
}
