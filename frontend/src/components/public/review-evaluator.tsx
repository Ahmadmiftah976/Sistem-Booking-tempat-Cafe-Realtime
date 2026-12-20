"use client";
import { useState, type FormEvent } from "react";

type EvalResult = {
  summary: { grade: string; similarity_score: number; notes: string };
  source: string;
  is_simulation: boolean;
  attempts: number;
};

export function ReviewEvaluator({ bookingId }: { bookingId: string }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState<EvalResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const response = await fetch("/api/customer?review-evaluate=1", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ review_text: text, booking_id: bookingId }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? "Could not evaluate review.");
      setResult(data as EvalResult);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Evaluation failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="review-evaluator" aria-label="Simulated review evaluator">
      <h3>Share a review (simulated AI evaluator)</h3>
      <p>Feedback is scored for demonstration only and does not affect booking or payment status.</p>
      <form onSubmit={submit}>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="How was your visit, coffee, and seating?"
          rows={3}
          minLength={3}
          maxLength={1000}
          required
        />
        <button type="submit" disabled={busy}>
          {busy ? "Evaluating…" : "Evaluate review"}
        </button>
      </form>
      {error && <p role="alert" className="auth-error">{error}</p>}
      {result && (
        <div className="api-note" role="status">
          <strong>Grade {result.summary.grade}</strong> · Score {result.summary.similarity_score} ·{" "}
          <span>source: {result.source}</span> · <span>simulation</span>
          <p>{result.summary.notes}</p>
        </div>
      )}
    </section>
  );
}
