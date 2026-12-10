import { useCallback, useEffect, useState } from "react";

/** Load something from the API, with an error message and a reload. */
export function useLoad<T>(load: () => Promise<T>, enabled = true) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      setData(await load());
      setError(null);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not load this page");
    }
  }, [load]);

  useEffect(() => {
    if (enabled) {
      void reload();
    }
  }, [enabled, reload]);

  return { data, error, reload };
}
