export function defaultWindow(now: Date): {
  start_time: string;
  end_time: string;
} {
  const start = now.getTime();
  return {
    start_time: new Date(start).toISOString(),
    end_time: new Date(start + 2 * 60 * 60 * 1000).toISOString(),
  };
}
