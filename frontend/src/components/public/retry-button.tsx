"use client";
export function RetryButton() { return <button className="text-action" onClick={() => window.location.reload()}>Try again <span aria-hidden="true">↻</span></button>; }
