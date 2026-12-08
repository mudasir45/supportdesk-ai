export function starterPrompts(questions: string[]): string[] {
  const seen = new Set<string>();
  const prompts: string[] = [];
  for (const raw of questions) {
    const prompt = raw.trim();
    if (!prompt) continue;
    const key = prompt.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    prompts.push(prompt);
    if (prompts.length === 4) break;
  }
  return prompts;
}
