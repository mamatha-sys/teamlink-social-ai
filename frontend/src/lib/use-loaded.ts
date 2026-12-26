import { useCallback, useEffect, useState } from "react";

import { useFailure } from "@/components/shell";
import { api } from "@/lib/api";

/** Loads one path. Also reloads it every few seconds while `pollWhile` says so. */
export function useLoaded<T>(path: string, pollWhile?: (data: T) => boolean) {
  const failure = useFailure();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    try {
      setData(await api<T>("GET", path));
      setError("");
    } catch (e) {
      setError(failure(e));
    }
  }, [path, failure]);

  useEffect(() => {
    // The state is set after the request finishes, not while the effect runs.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void reload();
  }, [reload]);

  const polling = data !== null && (pollWhile?.(data) ?? false);
  useEffect(() => {
    if (!polling) return;
    const timer = setInterval(() => void reload(), 3000);
    return () => clearInterval(timer);
  }, [polling, reload]);

  return { data, error, reload };
}
