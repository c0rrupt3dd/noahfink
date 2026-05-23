import { forwardRef } from "react";

export const NavyGlow = forwardRef<HTMLDivElement>(function NavyGlow(_, ref) {
  return (
    <div className="navy-glow" ref={ref} aria-hidden>
      <div className="navy-glow__base" />
      <div className="navy-glow__blob" />
    </div>
  );
});
