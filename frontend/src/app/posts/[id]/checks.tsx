import type { Post } from "@/lib/api";
import { moment, rupees } from "@/lib/format";
import { m } from "@/lib/messages";

const t = m.posts;

export function MediaChecks({ post }: { post: Post }) {
  const checks = post.media_report?.checks ?? [];
  if (checks.length === 0) return null;
  const wrong = checks.filter((c) => !c.ok);
  return (
    <details open={wrong.length > 0}>
      <summary className={wrong.length ? "bad" : "good"}>
        {wrong.length ? t.mediaBad : t.mediaGood} ({checks.length - wrong.length}/{checks.length})
      </summary>
      <ul className="rows">
        {checks.map((c) => (
          <li key={c.name}>
            <span>{t.mediaChecks[c.name.replace(/_\d+_/, "_")] ?? c.name}</span>
            <span className={c.ok ? "" : "bad"}>{c.value ?? "–"}</span>
          </li>
        ))}
      </ul>
    </details>
  );
}

export function Checks({ post }: { post: Post }) {
  const { report } = post;
  if (!report) return <p>{t.notChecked}</p>;
  const enough = report.score >= report.pass_score;
  const verdict = report.passed ? t.passed : enough ? t.redPoints : t.notPassed;
  const proved = (post.content?.claims ?? []).filter(
    (c) => c.source_quote && !post.flags.some((f) => f.kind === "claim" && f.quote === c.quote),
  );
  return (
    <section className="panel spaced">
      <h2>
        {t.checks}: {report.score}/100
      </h2>
      {report.is_mock && <p className="notice">{t.mockReport}</p>}
      <p className={report.passed ? "good" : "bad"}>{verdict}</p>
      <ul className="rows">
        {Object.entries(t.scoreParts).map(([key, label]) => (
          <li key={key}>
            <span>{label}</span>
            <span>
              {report.scores[key]}/{t.scoreMax[key]}
            </span>
          </li>
        ))}
      </ul>
      {report.problems.map((p, i) => (
        <div key={i} className="part">
          <strong>{p.where}</strong>: {p.what}
          <small>{p.fix}</small>
        </div>
      ))}
      <MediaChecks post={post} />
      {proved.length > 0 && (
        <>
          <h3>{t.proved}</h3>
          <ul>
            {proved.map((c) => (
              <li key={c.quote}>
                <span lang={post.language}>{c.quote}</span>
                <small>
                  {t.proof} “{c.source_quote}”
                </small>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

export function History({ post }: { post: Post }) {
  return (
    <section className="panel spaced">
      <h2>{t.history}</h2>
      <ul className="rows">
        {post.decisions.map((d) => (
          <li key={d.at}>
            <span>
              {t.decisions[d.decision] ?? d.decision}
              {d.comments && <small>“{d.comments}”</small>}
            </span>
            <span>
              {d.by}, {moment(d.at)}
            </span>
          </li>
        ))}
        {post.versions.map((v) => (
          <li key={v.version}>
            <span>
              {t.version} {v.version}
              {v.score !== null && ` · ${v.score}/100`}
              {v.is_mock && <> <span className="tag-mock">{m.home.mock}</span></>}
            </span>
            <span>
              {v.author}, {moment(v.created_at)}
            </span>
          </li>
        ))}
        <li>
          <span>{t.cost}</span>
          <span>{rupees(post.cost_inr)}</span>
        </li>
      </ul>
    </section>
  );
}
