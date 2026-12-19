export function createLogger(write = console.log) {
  return (level, event, fields = {}) => {
    write(JSON.stringify({
      timestamp: new Date().toISOString(),
      service_name: "cafeseat-realtime-server",
      level,
      event,
      ...fields,
    }));
  };
}
