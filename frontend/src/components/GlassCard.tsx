import type { ReactNode } from 'react';

interface GlassCardProps {
  title?: string;
  subtitle?: string;
  children: ReactNode;
  className?: string;
}

export function GlassCard({ title, subtitle, children, className = '' }: GlassCardProps) {
  return (
    <section className={`rounded-sm border border-[#363c4e] bg-[#171b26]/90 p-5 backdrop-blur-[10px] ${className}`}>
      {(title || subtitle) && (
        <header className="mb-4 border-b border-[#363c4e] pb-3">
          {title ? <h2 className="text-sm font-semibold uppercase tracking-[0.25em] text-slate-100">{title}</h2> : null}
          {subtitle ? <p className="mt-2 text-sm text-slate-400">{subtitle}</p> : null}
        </header>
      )}
      {children}
    </section>
  );
}
