/** A table whose rows carry a bar, so the size is seen and the number can be read. */
export function BarTable({
  rows,
  head,
  show,
}: {
  rows: { key: string; label: string; value: number | null }[];
  head: [string, string];
  show: (value: number | null) => string;
}) {
  const most = Math.max(...rows.map((r) => r.value ?? 0), 0);
  return (
    <div className="table">
      <table>
        <thead>
          <tr>
            <th>{head[0]}</th>
            <th aria-hidden="true" />
            <th className="num">{head[1]}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.key} title={`${r.label}: ${show(r.value)}`}>
              <td>{r.label}</td>
              <td className="bar-cell" aria-hidden="true">
                {r.value !== null && r.value > 0 && (
                  <span className="bar" style={{ width: `${(100 * r.value) / most}%` }} />
                )}
              </td>
              <td className="num">{show(r.value)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
