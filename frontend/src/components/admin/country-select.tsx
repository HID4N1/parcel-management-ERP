import { countries } from "@/lib/countries";

export function CountrySelect({ value, onChange, required = false, disabled = false, invalid = false, describedBy }: { value: string; onChange: (value: string) => void; required?: boolean; disabled?: boolean; invalid?: boolean; describedBy?: string }) {
  return <select value={value} onChange={event => onChange(event.target.value)} required={required} disabled={disabled} aria-invalid={invalid} aria-describedby={describedBy}><option value="">Sélectionner un pays</option>{countries.map(country => <option key={country.code} value={country.code}>{country.name}</option>)}</select>;
}
