import { Check, ChevronDown, CircleAlert, LoaderCircle } from 'lucide-react';
import { Dialog as D, Select as S, Slider as Sl, Switch as Sw, ToggleGroup as T, Tooltip as Tt } from 'radix-ui';
import { useId, type ComponentProps, type ReactNode } from 'react';
import { useMode } from './mode';

type Kind = 'primary' | 'secondary' | 'quiet' | 'danger';
export function Button({ kind = 'primary', busy = false, children, className = '', disabled, ...p }: ComponentProps<'button'> & { kind?: Kind; busy?: boolean }) {
  return <button type="button" {...p} disabled={disabled || busy} aria-busy={busy || undefined} className={`btn btn-${kind} ${className}`}>{busy && <LoaderCircle className="spin" aria-hidden="true" />}{children}</button>;
}
export function IconButton({ label, children, ...p }: ComponentProps<'button'> & { label: string }) {
  return <Tip text={label}><button type="button" {...p} aria-label={label} className="btn btn-quiet btn-icon">{children}</button></Tip>;
}

export function Tip({ text, children }: { text: string; children: ReactNode }) {
  const mode = useMode();
  return <Tt.Root><Tt.Trigger asChild>{children}</Tt.Trigger><Tt.Portal><Tt.Content data-mode={mode} className="tip" sideOffset={6} collisionPadding={12}>{text}</Tt.Content></Tt.Portal></Tt.Root>;
}

interface FieldProps { label: string; hint?: string; error?: string }
export function TextField({ label, hint, error, multiline, ...p }: FieldProps & { multiline?: boolean } & Omit<ComponentProps<'input'> & ComponentProps<'textarea'>, 'ref'>) {
  const id = useId(), note = hint || error ? `${id}n` : undefined;
  const shared = { ...p, id, className: 'input', 'aria-invalid': !!error || undefined, 'aria-describedby': note };
  return (
    <div className="field"><label htmlFor={id}>{label}</label>
      {multiline ? <textarea {...shared} /> : <input {...shared} />}
      {error ? <span className="err" id={note} role="alert"><CircleAlert aria-hidden="true" />{error}</span> : hint && <span className="hint" id={note}>{hint}</span>}
    </div>
  );
}
export function SelectField({ label, options, value, onChange }: { label: string; options: string[]; value: string; onChange: (v: string) => void }) {
  const id = useId(), mode = useMode();
  return (
    <div className="field"><span className="lbl" id={id}>{label}</span>
      <S.Root value={value} onValueChange={onChange}>
        <S.Trigger className="select" aria-labelledby={id}><S.Value /><S.Icon asChild><ChevronDown aria-hidden="true" /></S.Icon></S.Trigger>
        <S.Portal><S.Content data-mode={mode} className="menu" position="popper" sideOffset={4}><S.Viewport>
          {options.map(o => <S.Item className="menu-item" value={o} key={o}><S.ItemText>{o}</S.ItemText><S.ItemIndicator><Check aria-hidden="true" /></S.ItemIndicator></S.Item>)}
        </S.Viewport></S.Content></S.Portal>
      </S.Root></div>
  );
}
export function SwitchField({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  const id = useId();
  return <div className="switch-row"><Sw.Root id={id} className="switch" checked={checked} onCheckedChange={onChange}><Sw.Thumb asChild><i /></Sw.Thumb></Sw.Root><label htmlFor={id}>{label}</label></div>;
}
export function Segmented<V extends string>({ label, options, value, onChange }: { label: string; options: { value: V; label: string; icon?: ReactNode }[]; value: V; onChange: (v: V) => void }) {
  return <T.Root type="single" className="seg" aria-label={label} value={value} onValueChange={v => v && onChange(v as V)}>{options.map(o => <T.Item key={o.value} value={o.value}>{o.icon}{o.label}</T.Item>)}</T.Root>;
}
/** المنزلق من اليسار إلى اليمين ليوافق اتجاه الميزان: يمينًا يزيد الطلب. */
export function SliderField({ label, value, onChange, min, max, step = 1, text }: { label: string; value: number; onChange: (v: number) => void; min: number; max: number; step?: number; text: string }) {
  return <Sl.Root dir="ltr" className="slider" min={min} max={max} step={step} value={[value]} onValueChange={v => onChange(v[0] ?? value)}><Sl.Track className="slider-track"><Sl.Range className="slider-range" /></Sl.Track><Sl.Thumb className="slider-thumb" aria-label={label} aria-valuetext={text} /></Sl.Root>;
}

export function Dialog({ open, onOpenChange, title, description, children }: { open: boolean; onOpenChange: (o: boolean) => void; title: string; description: string; children: ReactNode }) {
  const mode = useMode();
  return <D.Root open={open} onOpenChange={onOpenChange}><D.Portal><D.Overlay className="scrim" data-mode={mode}><D.Content className="dialog"><D.Title>{title}</D.Title><D.Description className="hint">{description}</D.Description>{children}</D.Content></D.Overlay></D.Portal></D.Root>;
}
