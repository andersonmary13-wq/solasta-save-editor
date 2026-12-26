import { loadPyodide } from "./runtime/pyodide.mjs";

async function fetchLocal(path) {
  const response = await fetch(new URL(path, self.location.href), {
    mode: "same-origin",
  });
  if (!response.ok) throw new Error("Editor files unavailable");
  return response;
}

async function initialize() {
  const runtime = await loadPyodide({
    indexURL: new URL("./runtime/", self.location.href).href,
  });
  const files = await (await fetchLocal("./core/files.json")).json();
  await Promise.all(
    files.map(async (name) => {
      const data = await (await fetchLocal("./core/" + name)).arrayBuffer();
      runtime.FS.writeFile(name, new Uint8Array(data));
    }),
  );
  runtime.runPython("from session import dispatch");
  return runtime.globals.get("dispatch");
}

let ready;
let queue = Promise.resolve();
function copyBytes(proxy) {
  try {
    return proxy.toJs().slice().buffer;
  } finally {
    proxy.destroy();
  }
}

self.onmessage = ({ data }) => {
  queue = queue.then(async () => {
    const { serial, bytes, ...message } = data;
    let dispatch;
    try {
      ready ??= initialize();
      dispatch = await ready;
      const result = dispatch(
        JSON.stringify(message),
        bytes ? new Uint8Array(bytes) : undefined,
      );
      if (message.method === "export") {
        const copy = copyBytes(result);
        self.postMessage({ serial, result: copy }, [copy]);
      } else if (["apply", "undo", "reset"].includes(message.method)) {
        const state = JSON.parse(result);
        const checkpoint = state.dirty
          ? copyBytes(
              dispatch(
                JSON.stringify({ id: message.id, method: "checkpoint" }),
              ),
            )
          : null;
        self.postMessage(
          { serial, result: state, checkpoint },
          checkpoint ? [checkpoint] : [],
        );
      } else {
        self.postMessage({ serial, result: JSON.parse(result) });
      }
    } catch (error) {
      if (!dispatch) ready = null;
      const last = String(error.message).trim().split("\n").pop();
      const message = last.replace(/^[\w.]+(?:Error|Exception): /, "");
      self.postMessage({ serial, error: dispatch ? message : "runtime" });
    }
  });
};
