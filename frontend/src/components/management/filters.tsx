"use client";

import { Children, useId, useState, type KeyboardEvent, type ReactNode } from "react";
import styles from "./filters.module.css";

export type FilterOption = { value: string; label: string };

/** Search first, then filters. On small screens several filters fold behind one button. */
export function FilterBar({ searchLabel, search, onSearch, activeCount = 0, onClear, children }: { searchLabel: string; search: string; onSearch: (value: string) => void; activeCount?: number; onClear: () => void; children?: ReactNode }) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const foldable = Children.toArray(children).length > 1;
  return <div className={styles.bar} role="search">
    <label className={styles.search}>{searchLabel}
      <span className={styles.searchBox}>
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5" /><path d="m16 16 4.5 4.5" /></svg>
        <input type="search" value={search} onChange={event => onSearch(event.target.value)} />
      </span>
    </label>
    {foldable && <button type="button" className={styles.toggle} aria-expanded={open} aria-controls={id} onClick={() => setOpen(value => !value)}>Filtres{activeCount > 0 && ` (${activeCount})`}</button>}
    <div id={id} className={styles.groups} data-folded={foldable && !open}>{children}</div>
    {(search || activeCount > 0) && <button type="button" className={styles.clear} onClick={onClear}>Effacer les filtres</button>}
  </div>;
}

/** Every option stays visible and applies in one click. The empty value means "no filter". */
export function ChoiceFilter({ label, value, options, onChange }: { label: string; value: string; options: FilterOption[]; onChange: (value: string) => void }) {
  const id = useId();
  return <div className={styles.group} role="radiogroup" aria-labelledby={id}>
    <span id={id} className={styles.label}>{label}</span>
    <div className={styles.choices}>{options.map(option => <label key={option.value} className={styles.choice} data-active={value === option.value && !!option.value}>
      <input type="radio" name={id} value={option.value} checked={value === option.value} onChange={() => onChange(option.value)} /><span>{option.label}</span>
    </label>)}</div>
  </div>;
}

const normalize = (text: string) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/** For long lists: type to narrow the options. */
export function SearchFilter({ label, allLabel, value, options, onChange }: { label: string; allLabel: string; value: string; options: FilterOption[]; onChange: (value: string) => void }) {
  const id = useId();
  const [open, setOpen] = useState(false), [text, setText] = useState(""), [index, setIndex] = useState(0);
  const selected = options.find(option => option.value === value)?.label || "";
  const matches = [...(text ? [] : [{ value: "", label: allLabel }]), ...options.filter(option => normalize(option.label).includes(normalize(text.trim())))];
  function show() { if (!open) { setText(""); setIndex(0); setOpen(true); } }
  function choose(option: FilterOption) { setOpen(false); setText(""); if (option.value !== value) onChange(option.value); }
  function move(next: number) { setIndex(next); document.getElementById(`${id}-${next}`)?.scrollIntoView({ block: "nearest" }); }
  function key(event: KeyboardEvent) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) show();
      else if (matches.length) move((index + (event.key === "ArrowDown" ? 1 : -1) + matches.length) % matches.length);
    } else if (event.key === "Enter" && open) { event.preventDefault(); if (matches[index]) choose(matches[index]); }
    else if (event.key === "Escape" && open) { event.preventDefault(); setOpen(false); }
  }
  return <div className={styles.group}>
    <label className={styles.label} htmlFor={id}>{label}</label>
    <div className={styles.combo}>
      <input id={id} type="text" role="combobox" autoComplete="off" aria-autocomplete="list" aria-expanded={open} aria-controls={`${id}-list`} aria-activedescendant={open && matches[index] ? `${id}-${index}` : undefined}
        data-active={!!value} value={open ? text : selected} placeholder={open && selected ? selected : allLabel}
        onFocus={show} onClick={show} onBlur={() => setOpen(false)} onKeyDown={key} onChange={event => { setOpen(true); setText(event.target.value); setIndex(0); }} />
      {open && <ul id={`${id}-list`} role="listbox" aria-label={label} className={styles.list} onMouseDown={event => event.preventDefault()}>
        {matches.map((option, position) => <li key={option.value} id={`${id}-${position}`} role="option" aria-selected={option.value === value} data-highlighted={position === index} onMouseMove={() => setIndex(position)} onClick={() => choose(option)}>{option.label}</li>)}
        {!matches.length && <li role="presentation" className={styles.empty}>Aucun résultat</li>}
      </ul>}
    </div>
  </div>;
}
