import { useEffect, useState } from "react";
import { request } from "./api";
import { Button, Card, Toast } from "./ui";

const MAX_FILES = 3;
const MAX_BYTES = 5 * 1024 ** 2;

export default function Glossary({ url }) {
  const [files, setFiles] = useState([]);
  const [glossary, setGlossary] = useState(null);
  const [busy, setBusy] = useState("Loading glossary…");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    request(url).then(data => {
      if (active) setGlossary(data);
    }).catch(err => {
      if (active) setError(err.message);
    }).finally(() => {
      if (active) setBusy("");
    });
    return () => { active = false; };
  }, [url]);

  const invalid = files.length > MAX_FILES ? "Select up to three PDFs." :
    files.some(file => !/\.pdf$/i.test(file.name) || !file.size || file.size > MAX_BYTES)
      ? "Each file must be a nonempty PDF of 5 MB or less." : "";

  async function update(method) {
    setBusy(method === "POST" ? "Reading PDFs..." : "Deleting glossary…");
    setError("");
    setNotice("");
    try {
      if (method === "POST") {
        const body = new FormData();
        files.forEach(file => body.append("files", file));
        const result = await request(url, { method, body });
        setGlossary(result);
        setFiles([]);
        setNotice("Glossary saved.");
      } else {
        await request(url, { method });
        setGlossary(null);
        setNotice("Glossary deleted.");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  return <Card>
    <h2>PDF glossary</h2>
    <p>Upload up to 3 PDFs, 5 MB each. Meanings come only from the uploaded PDF text. Scans may need OCR first.</p>
    <label>Choose PDFs
      <input type="file" accept=".pdf,application/pdf" multiple disabled={!!busy}
        onChange={event => {
          setFiles(Array.from(event.target.files));
          setError("");
          event.target.value = "";
        }} />
    </label>
    {!!files.length && <ul>{files.map((file, i) => <li key={i}>
      {file.name} ({Math.ceil(file.size / 1024)} KB){" "}
      <Button disabled={!!busy} aria-label={"Remove " + file.name}
        onClick={() => setFiles(files.filter((_, index) => index !== i))}>Remove</Button>
    </li>)}</ul>}
    <Button disabled={!!busy || !files.length || !!invalid} onClick={() => update("POST")}>
      {busy === "Reading PDFs..." ? busy : "Generate glossary"}
    </Button>
    {(error || invalid) && <p className="inline-error" role="alert">{error || invalid}</p>}
    <Toast message={busy || notice} />
    {glossary && <>
      <h3>{glossary.terms.length} verified {glossary.terms.length === 1 ? "term" : "terms"}</h3>
      {glossary.truncated && <p>Only the first 24,000 characters were used.</p>}
      {glossary.dropped_count > 0 && <p>{glossary.dropped_count} suggestions were excluded.</p>}
      {glossary.skipped_files.map((file, i) => <p key={i}>{file.filename}: {file.reason}</p>)}
      <dl>{glossary.terms.map(item => <div key={item.term}>
        <dt><strong>{item.term}</strong></dt>
        <dd>{item.meaning}<blockquote>{item.evidence}</blockquote>
          <p>{item.source_file}, page {item.page}</p></dd>
      </div>)}</dl>
      <Button disabled={!!busy} onClick={() => update("DELETE")}>Delete glossary</Button>
    </>}
  </Card>;
}

