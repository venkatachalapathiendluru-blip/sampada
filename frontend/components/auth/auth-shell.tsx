import Image from "next/image";
import Link from "next/link";
import { Brand } from "@/components/brand";

type AuthShellProps = {
  eyebrow: string;
  title: string;
  description: string;
  bullets: string[];
  children: React.ReactNode;
};

export function AuthShell({ eyebrow, title, description, bullets, children }: AuthShellProps) {
  return (
    <main className="auth-shell">
      <aside className="auth-visual" aria-label="EDR GROUPS">
        <Image src="/assets/banners/estate-aerial.jpeg" alt="Aerial view of a residential property landscape" fill priority sizes="(max-width: 900px) 0px, 48vw" className="auth-visual-image" />
        <div className="auth-visual-overlay" />
        <div className="auth-visual-content">
          <Brand variant="light" />
          <div className="auth-story">
            <span className="auth-story-kicker">A clearer way to find your place</span>
            <h1>{title}</h1>
            <p>{description}</p>
            <div className="auth-trust-list">
              {bullets.map((bullet, index) => (
                <div key={bullet} className="auth-trust-item">
                  <span className="auth-trust-number">0{index + 1}</span>
                  <span>{bullet}</span>
                </div>
              ))}
            </div>
          </div>
          <p className="auth-visual-foot">EDR GROUPS PVT LTD · Residential plots · Tirupati</p>
        </div>
      </aside>

      <section className="auth-form-pane">
        <div className="auth-mobile-head">
          <Brand />
          <Link href="/" className="auth-back-link">Back to website</Link>
        </div>
        <div className="auth-form-wrap">
          <div className="auth-form-heading">
            <span className="auth-eyebrow">{eyebrow}</span>
            <h2>{title}</h2>
          </div>
          {children}
          <p className="auth-form-note">Your information stays within your EDR account and is used to support your property enquiry.</p>
          <Link href="/" className="auth-desktop-back">← Back to website</Link>
        </div>
      </section>
    </main>
  );
}
