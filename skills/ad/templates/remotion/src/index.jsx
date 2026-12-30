import gsap from "gsap";
import { useLayoutEffect, useRef } from "react";
import { AbsoluteFill, Composition, registerRoot, useCurrentFrame, useVideoConfig } from "remotion";

const FPS = 30;
const SECONDS = __SECONDS__;

// For an overlay, remove backgroundColor and the "glow" element.
const center = { alignItems: "center", justifyContent: "center", gap: 48, textAlign: "center" };

const Ad = () => {
  const root = useRef(null);
  const timeline = useRef(null);
  const time = useCurrentFrame() / useVideoConfig().fps;

  useLayoutEffect(() => {
    const context = gsap.context(() => {
      timeline.current = gsap
        .timeline({ paused: true })
        .fromTo(".glow", { scale: 0.7 }, { scale: 1.25, duration: SECONDS, ease: "none" }, 0)
        .fromTo(".name", { opacity: 0, y: 120 }, { opacity: 1, y: 0, duration: 0.6, ease: "power3.out" }, 0.1)
        .fromTo(".price", { opacity: 0, scale: 0.5 }, { opacity: 1, scale: 1, duration: 0.5, ease: "back.out(2)" }, 0.6)
        .fromTo(".action", { opacity: 0, y: 80 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }, 1.1);
    }, root);
    return () => context.revert();
  }, []);

  // Remotion owns the clock: GSAP only ever shows the exact frame being rendered.
  useLayoutEffect(() => {
    timeline.current.seek(time);
  }, [time]);

  return (
    <AbsoluteFill ref={root} style={{ backgroundColor: "#10231b", color: "#fff", fontFamily: "Inter, sans-serif" }}>
      <AbsoluteFill className="glow" style={{ background: "radial-gradient(circle, #3f8f6b 0%, transparent 65%)" }} />
      <AbsoluteFill style={center}>
        <div className="name" style={{ fontSize: 170, fontWeight: 800, lineHeight: 1 }}>Product</div>
        <div className="price" style={{ fontSize: 72 }}>19 €</div>
        <div className="action" style={{ padding: "32px 64px", borderRadius: 999, background: "#fff", color: "#10231b", fontSize: 60, fontWeight: 700 }}>
          Order yours
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

registerRoot(() => (
  <Composition id="Ad" component={Ad} fps={FPS} durationInFrames={Math.round(SECONDS * FPS)} width={__WIDTH__} height={__HEIGHT__} />
));
