"use client";

import { useEffect, useEffectEvent, useRef, useState, useSyncExternalStore, type ReactNode, type Ref } from "react";
import { createPortal } from "react-dom";
import styles from "./popup.module.css";

type Tone = "success" | "error" | "warning" | "info";
const HOST = "popup-host";
const AUTO_CLOSE_MS = 6000;
const noSubscription = () => () => {};
const icons: Record<Tone, ReactNode> = {
  success: <path d="m7.5 12.5 3 3 6-7" />,
  error: <path d="M12 7v6M12 16.5v.01" />,
  warning: <path d="M12 7v6M12 16.5v.01" />,
  info: <path d="M12 11v6M12 7.5v.01" />,
};

/**
 * Shows a message above the page for as long as it is rendered. Successes close by themselves;
 * everything else waits for the user. Pass onClose to clear the state that rendered it.
 */
export function Popup({ tone, children, action, onClose, dismissible = true, messageRef }: { tone: Tone; children: ReactNode; action?: ReactNode; onClose?: () => void; dismissible?: boolean; messageRef?: Ref<HTMLParagraphElement> }) {
  const host = useSyncExternalStore(noSubscription, () => document.getElementById(HOST), () => null);
  const [hidden, setHidden] = useState(false), [paused, setPaused] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const close = useEffectEvent(() => { setHidden(true); onClose?.(); });
  const visible = !!host && !hidden;
  const hasAction = !!action;
  useEffect(() => {
    if (!visible || tone !== "success" || paused) return;
    const timer = setTimeout(() => close(), AUTO_CLOSE_MS);
    return () => clearTimeout(timer);
  }, [visible, tone, paused]);
  useEffect(() => {
    const element = box.current;
    if (!visible || !element) return;
    // An open panel traps the keyboard, so a pop-up with an action must receive focus to be reachable.
    if (hasAction && document.querySelector("[aria-modal=true]")) element.querySelector<HTMLElement>("p")?.focus();
    // Native listener: panels listen on document and would otherwise handle these keys too.
    function key(event: KeyboardEvent) { if (event.key === "Tab" || event.key === "Escape") event.stopPropagation(); if (event.key === "Escape" && dismissible) dismiss(); }
    element.addEventListener("keydown", key);
    return () => element.removeEventListener("keydown", key);
    function dismiss() { returnFocus(element); close(); }
  }, [visible, hasAction, dismissible]);
  if (!host || hidden) return null;
  return createPortal(<div ref={box} className={styles.popup} data-tone={tone} role={tone === "error" || tone === "warning" ? "alert" : "status"}
    onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)} onFocus={() => setPaused(true)} onBlur={() => setPaused(false)}>
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9.5" />{icons[tone]}</svg>
    <div className={styles.content}><p ref={messageRef} tabIndex={-1}>{children}</p>{action && <div className={styles.actions}>{action}</div>}</div>
    {dismissible && <button type="button" className={styles.close} aria-label="Fermer le message" onClick={() => { returnFocus(box.current); setHidden(true); onClose?.(); }}>×</button>}
  </div>, host);
}
function returnFocus(from: HTMLElement | null) {
  if (from?.contains(document.activeElement)) document.querySelector<HTMLElement>("[aria-modal=true] button")?.focus();
}

type Question = { id: number; message: string; confirmLabel: string; cancelLabel: string; answer: (accepted: boolean) => void };
let question: Question | null = null, lastId = 0;
const listeners = new Set<() => void>();
function setQuestion(next: Question | null) { question = next; listeners.forEach(listener => listener()); }

/** Replaces window.confirm. Resolves to false when the user cancels or presses Escape. */
export function askConfirmation(message: string, confirmLabel = "Abandonner", cancelLabel = "Continuer la saisie"): Promise<boolean> {
  if (question) return Promise.resolve(false);
  return new Promise(answer => setQuestion({ id: ++lastId, message, confirmLabel, cancelLabel, answer }));
}

let leaving = false;
/** Capture-phase click handler: asks before a link leaves a page that has unsaved changes. */
export function guardLinkClick(event: MouseEvent) {
  if (leaving || !(event.target instanceof Element)) return;
  const link = event.target.closest<HTMLAnchorElement>("a[href]");
  if (!link || link.target === "_blank" || event.metaKey || event.ctrlKey || event.shiftKey) return;
  if (link.origin !== window.location.origin || link.pathname === window.location.pathname) return;
  event.preventDefault(); event.stopPropagation();
  void askConfirmation("Quitter cette page ? Les modifications non enregistrées seront perdues.", "Quitter la page").then(accepted => {
    if (!accepted) return;
    leaving = true;
    try { link.click(); } finally { leaving = false; }
  });
}

/** Rendered once by the root layout: the pop-up area and the confirmation dialog. */
export function PopupHost() {
  const current = useSyncExternalStore(listener => { listeners.add(listener); return () => { listeners.delete(listener); }; }, () => question, () => null);
  return <><div id={HOST} className={styles.host} />{current && <Confirmation key={current.id} question={current} />}</>;
}

function Confirmation({ question: current }: { question: Question }) {
  const ref = useRef<HTMLDialogElement>(null), settled = useRef(false);
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    const key = (event: KeyboardEvent) => event.stopPropagation();
    dialog.addEventListener("keydown", key);
    return () => dialog.removeEventListener("keydown", key);
  }, []);
  // Settles at once rather than on the later close event, so a new question can follow immediately.
  function finish(value: boolean) {
    if (settled.current) return;
    settled.current = true;
    ref.current?.close(); setQuestion(null); current.answer(value);
  }
  return <dialog ref={ref} className={styles.dialog} aria-labelledby="confirmation-message" onClose={() => finish(false)}>
    <p id="confirmation-message">{current.message}</p>
    <div><button type="button" autoFocus onClick={() => finish(false)}>{current.cancelLabel}</button><button type="button" className={styles.confirm} onClick={() => finish(true)}>{current.confirmLabel}</button></div>
  </dialog>;
}
