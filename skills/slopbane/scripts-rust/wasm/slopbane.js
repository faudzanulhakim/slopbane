// slopbane WASM loader. Usage:
//   const sb = await loadSlopbane("slopbane.wasm");   // or a URL / ArrayBuffer
//   const report = sb.scan("index.html", "<html>..."); // same JSON as CLI --json
export async function loadSlopbane(source) {
  const bytes =
    source instanceof ArrayBuffer || ArrayBuffer.isView(source)
      ? source
      : await (await fetch(source)).arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const ex = instance.exports;
  const enc = new TextEncoder();
  const dec = new TextDecoder();
  function write(bytesIn) {
    const ptr = ex.slopbane_alloc(bytesIn.length);
    new Uint8Array(ex.memory.buffer, ptr, bytesIn.length).set(bytesIn);
    return ptr;
  }
  return {
    scan(name, text) {
      const nb = enc.encode(name);
      const tb = enc.encode(text);
      const np = write(nb);
      const tp = write(tb);
      const out = ex.slopbane_scan(np, nb.length, tp, tb.length);
      const view = new DataView(ex.memory.buffer, out, 4);
      const len = view.getUint32(0, true);
      const json = dec.decode(new Uint8Array(ex.memory.buffer, out + 4, len));
      ex.slopbane_free(np, nb.length);
      ex.slopbane_free(tp, tb.length);
      ex.slopbane_free(out, 4 + len);
      return JSON.parse(json);
    },
  };
}
