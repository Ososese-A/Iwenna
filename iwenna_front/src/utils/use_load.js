import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "./api_action";

/** Loads one address, keeps the old answer on screen while reloading, and ignores late answers. */
export function useLoad(path) {
  const [state, setState] = useState({ answer: null, error: "", loading: true });
  const latest = useRef(0);

  const load = useCallback(async () => {
    const number = ++latest.current;
    setState((old) => ({ ...old, loading: true }));
    try {
      const answer = await api(path);
      if (number === latest.current) setState({ answer, error: "", loading: false });
    } catch (error) {
      if (number === latest.current) {
        setState((old) => ({ ...old, error: error.message, loading: false }));
      }
    }
  }, [path]);

  useEffect(() => {
    load();
    return () => {
      latest.current += 1;
    };
  }, [load]);

  const setAnswer = useCallback((answer) => setState({ answer, error: "", loading: false }), []);
  return { ...state, load, setAnswer };
}

/** Calls `action` again and again while `active` is true. */
export function useRepeat(action, active, everyMs = 2000) {
  useEffect(() => {
    if (!active) return undefined;
    const timer = setInterval(action, everyMs);
    return () => clearInterval(timer);
  }, [action, active, everyMs]);
}
