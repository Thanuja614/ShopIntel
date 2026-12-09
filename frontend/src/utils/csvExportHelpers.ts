export function escapeCsvField(raw: string | number | null | undefined): string {
  const text = String(raw ?? '');
  if (/[",\n]/.test(text)) return `"${text.replace(/"/g, '""')}"`;
  return text;
}
