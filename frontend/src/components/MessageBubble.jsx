function renderHighlightedText(text, searchQuery) {
  if (!searchQuery || !text) {
    return text;
  }

  const escapedQuery = searchQuery.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const regex = new RegExp(`(${escapedQuery})`, "ig");
  const parts = String(text).split(regex);

  return parts.map((part, index) =>
    part.toLowerCase() === searchQuery.toLowerCase() ? (
      <mark key={`${part}-${index}`} className="rounded bg-yellow-200 px-1 text-slate-900">
        {part}
      </mark>
    ) : (
      part
    )
  );
}

export default function MessageBubble({ role, children, searchQuery, isSearchMatch = false }) {
  const content = renderHighlightedText(children, searchQuery);

  if (role === "user") {
    return (
      <div className="flex justify-end" data-search-match={isSearchMatch ? "true" : "false"}>
        <div className="max-w-[85%] rounded-2xl rounded-tr-none bg-[var(--primary)] p-4 text-sm leading-relaxed text-white shadow-md">
          {content}
        </div>
      </div>
    );
  }

  return (
    <div className="flex max-w-[85%] gap-4" data-search-match={isSearchMatch ? "true" : "false"}>
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-[var(--primary)] dark:bg-slate-800">
        <span className="material-symbols-outlined text-lg">smart_toy</span>
      </div>
      <div className="rounded-2xl rounded-tl-none bg-slate-100 p-4 text-sm leading-relaxed text-slate-800 dark:bg-slate-800 dark:text-slate-200">
        {content}
      </div>
    </div>
  );
}
