// Fumadocs' code block with a word wrap button beside its copy button.
import { createContext, use, useState, type ComponentProps } from "react";
import { CodeBlock as Block } from "fumadocs-ui/components/codeblock";
import { buttonVariants } from "fumadocs-ui/components/ui/button";

/** Whether the code blocks inside start wrapped. */
export const Wrapped = createContext(false);

export function CodeBlock({ wrapped, ...props }: ComponentProps<typeof Block> & { wrapped?: boolean }) {
  const inside = use(Wrapped), [wrap, setWrap] = useState(wrapped ?? inside);
  return (
    <Block
      {...props}
      data-wrap={wrap || undefined}
      Actions={({ className, children }) => (
        <div className={`flex ${className}`}>
          <button type="button" title="Word wrap" aria-label="Word wrap" aria-pressed={wrap} onClick={() => setWrap(!wrap)}
            className={buttonVariants({ size: "icon-xs", className: "nc-wrap hover:text-fd-accent-foreground" })}>
            {/* Lucide's wrap-text, as the copy button's icon is Lucide's */}
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="m16 16-3 3 3 3M3 12h14.5a1 1 0 0 1 0 7H13M3 19h6M3 5h18" />
            </svg>
          </button>
          {children}
        </div>
      )}
    />
  );
}
