export type Cell = string | number | null | undefined;

export function csv(headers: readonly string[], rows: readonly (readonly Cell[])[]): string {
  const quote = (value: Cell) => {
    let text = String(value ?? '');
    // Neutralize spreadsheet formulas, including leading whitespace/control characters.
    if (typeof value === 'string' && (/^[\s\u0000-\u0020\u200b\ufeff]*[=+@-]/u.test(text) || /^[\t\r\n]/.test(text))) {
      text = "'" + text;
    }
    return '"' + text.replaceAll('"', '""') + '"';
  };
  return '\ufeff' + [headers, ...rows].map(row => row.map(quote).join(',')).join('\r\n') + '\r\n';
}

export function downloadCsv(filename: string, headers: string[], rows: Cell[][]) {
  const url = URL.createObjectURL(new Blob([csv(headers, rows)], { type: 'text/csv;charset=utf-8' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = filename.normalize('NFKC').replace(/[^\p{L}\p{N}_-]+/gu, '-').slice(0, 180) + '.csv';
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
