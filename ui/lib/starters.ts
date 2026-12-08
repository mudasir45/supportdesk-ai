function documentTitle(filename: string): string {
  const stripped = filename.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim();
  return stripped;
}

export function starterPrompts(businessName: string, filenames: string[]): string[] {
  const seen = new Set<string>();
  const titles: string[] = [];
  for (const filename of filenames) {
    const title = documentTitle(filename);
    if (!title) continue;
    const key = title.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    titles.push(title);
    if (titles.length === 3) break;
  }
  if (titles.length === 0) {
    return [`What can you tell me about ${businessName}?`];
  }
  return titles.map((title) => `What does "${title}" cover?`);
}
