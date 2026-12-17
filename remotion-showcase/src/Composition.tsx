import {
  AbsoluteFill,
  Easing,
  Interactive,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { wipe } from "@remotion/transitions/wipe";
import { slide } from "@remotion/transitions/slide";

const ink = "#150e10";
const cream = "#fff2db";
const red = "#fd4939";
const mutedCream = "#d6bfae";
const display = '"Arial Black", "Segoe UI Black", sans-serif';
const body = '"Segoe UI", Arial, sans-serif';
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const easeOut = { ...clamp, easing: Easing.bezier(0.16, 1, 0.3, 1) };

function TromboneMotif({ color }: { readonly color: string }) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <div
      aria-hidden
      style={{
        position: "absolute",
        right: -245,
        top: -162,
        width: 1090,
        height: 1340,
        rotate: "-19deg",
        translate: `0px ${interpolate(frame, [0, fps * 3], [50, -8], easeOut)}px`,
      }}
    >
      {[0, 1, 2, 3, 4].map((index) => (
        <div
          key={index}
          style={{
            position: "absolute",
            inset: index * 62,
            borderRadius: 600,
            border: `3px solid ${color}`,
            opacity: 0.45 - index * 0.065,
          }}
        />
      ))}
      <div
        style={{
          position: "absolute",
          width: 288,
          height: 288,
          top: 468,
          left: 398,
          borderRadius: "50%",
          border: `6px solid ${color}`,
        }}
      />
    </div>
  );
}

function Opening() {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill
      style={{
        backgroundColor: red,
        color: ink,
        overflow: "hidden",
        fontFamily: body,
      }}
    >
      <TromboneMotif color="#801f1c" />
      <Interactive.Div
        name="Episode label"
        style={{
          position: "absolute",
          left: 132,
          top: 128,
          fontSize: 40,
          fontWeight: 800,
          letterSpacing: 5,
        }}
      >
        ORCHESTRATED WAY / EPISODE 26
      </Interactive.Div>
      <div
        style={{
          position: "absolute",
          left: 132,
          top: 283,
          overflow: "hidden",
        }}
      >
        <Interactive.Div
          name="Opening headline"
          style={{
            fontFamily: display,
            fontWeight: 900,
            fontSize: 144,
            letterSpacing: -8,
            lineHeight: 0.92,
            translate: `0px ${interpolate(frame, [4, fps * 0.65], [180, 0], easeOut)}px`,
            opacity: interpolate(frame, [4, fps * 0.3], [0, 1], clamp),
          }}
        >
          THE JOURNEY OF A<br />
          TROMBONIST
        </Interactive.Div>
      </div>
      <Interactive.Div
        name="Guest credit"
        style={{
          position: "absolute",
          top: 687,
          left: 136,
          paddingTop: 23,
          minWidth: 440,
          borderTop: `4px solid ${ink}`,
          fontSize: 56,
          fontWeight: 750,
          opacity: interpolate(frame, [fps * 0.4, fps * 0.75], [0, 1], clamp),
        }}
      >
        With Rich Begel
      </Interactive.Div>
    </AbsoluteFill>
  );
}

function GuestLowerThird() {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <div
      style={{
        position: "absolute",
        left: 132,
        bottom: 141,
        width: 780,
        height: 192,
        clipPath: `inset(0 ${interpolate(frame, [0, fps * 0.42, fps * 5.25, fps * 5.68], [100, 0, 0, 100], easeOut)}% 0 0)`,
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: red,
          clipPath: "polygon(0 0, 100% 0, 94% 100%, 0 100%)",
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: "0 14px 8px 9px",
          background: "linear-gradient(108deg, #241719, #150e10)",
          clipPath: "polygon(0 0, 100% 0, 94% 100%, 0 100%)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 39,
          top: 22,
          fontFamily: body,
          opacity: interpolate(frame, [fps * 0.12, fps * 0.42], [0, 1], clamp),
          translate: `${interpolate(frame, [fps * 0.1, fps * 0.52], [-29, 0], easeOut)}px 0px`,
        }}
      >
        <Interactive.Div
          name="With label"
          style={{
            color: red,
            fontSize: 29,
            lineHeight: 1,
            fontWeight: 800,
            letterSpacing: 6,
          }}
        >
          WITH
        </Interactive.Div>
        <Interactive.Div
          name="Participant name"
          style={{
            fontFamily: display,
            color: cream,
            fontSize: 94,
            lineHeight: 0.98,
            fontWeight: 900,
            letterSpacing: -4.2,
            marginTop: 10,
          }}
        >
          RICH BEGEL
        </Interactive.Div>
      </div>
      <div
        aria-hidden
        style={{
          position: "absolute",
          top: 22,
          left: 191,
          width: 369,
          height: 3,
          background: red,
          scale: `${interpolate(frame, [fps * 0.23, fps * 0.65], [0, 1], easeOut)} 1`,
          transformOrigin: "left",
        }}
      />
    </div>
  );
}

function Interview() {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: ink, fontFamily: body }}>
      <div
        style={{
          position: "absolute",
          left: 65,
          right: 65,
          top: 60,
          bottom: 60,
          overflow: "hidden",
          border: "1px solid #a16053",
        }}
      >
        <OffthreadVideo
          name="Episode 26 excerpt"
          src={staticFile("episode-26-excerpt.mp4")}
          volume={(frame) =>
            interpolate(
              frame,
              [0, fps * 0.18, fps * 14.05, fps * 14.2],
              [0, 1, 1, 0],
              clamp,
            )
          }
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            scale: "1.15",
            transformOrigin: "50% 58%",
          }}
        />
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: "linear-gradient(0deg, #170e16a6 0%, transparent 44%)",
          }}
        />
      </div>
      <Interactive.Div
        name="Interview episode label"
        style={{
          position: "absolute",
          top: 82,
          right: 100,
          padding: "12px 17px",
          color: cream,
          backgroundColor: ink,
          fontSize: 30,
          fontWeight: 750,
          letterSpacing: 2,
        }}
      >
        EPISODE 26
      </Interactive.Div>
      <Sequence
        name="Guest lower third"
        from={Math.round(fps * 0.7)}
        durationInFrames={Math.round(fps * 5.7)}
      >
        <GuestLowerThird />
      </Sequence>
    </AbsoluteFill>
  );
}

function Closing() {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill
      style={{
        backgroundColor: cream,
        color: ink,
        overflow: "hidden",
        fontFamily: body,
      }}
    >
      <TromboneMotif color="#a95946" />
      <div
        style={{
          position: "absolute",
          left: 132,
          top: 190,
          width: 12,
          height: 554,
          background: red,
        }}
      />
      <Interactive.Div
        name="End card show name"
        style={{
          position: "absolute",
          left: 178,
          top: 208,
          fontFamily: display,
          fontSize: 146,
          fontWeight: 900,
          lineHeight: 0.92,
          letterSpacing: -8,
        }}
      >
        ORCHESTRATED
        <br />
        WAY
      </Interactive.Div>
      <Interactive.Div
        name="End card episode"
        style={{
          position: "absolute",
          left: 185,
          top: 601,
          fontSize: 54,
          fontWeight: 750,
          color: "#6d3e39",
          opacity: interpolate(frame, [fps * 0.25, fps * 0.72], [0, 1], clamp),
        }}
      >
        Episode 26 / Rich Begel
      </Interactive.Div>
      <div
        style={{
          position: "absolute",
          bottom: 106,
          left: 185,
          width: 588,
          height: 4,
          background: mutedCream,
        }}
      />
    </AbsoluteFill>
  );
}

export function Episode26Showcase() {
  const { fps } = useVideoConfig();

  return (
    <TransitionSeries name="Episode 26 teaser">
      <TransitionSeries.Sequence
        name="Animated opening"
        durationInFrames={Math.round(fps * 3.2)}
      >
        <Opening />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition
        presentation={wipe({ direction: "from-left" })}
        timing={linearTiming({
          durationInFrames: Math.round(fps * 0.5),
          easing: Easing.inOut(Easing.cubic),
        })}
      />
      <TransitionSeries.Sequence
        name="Interview excerpt"
        durationInFrames={Math.round(fps * 14.2)}
      >
        <Interview />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition
        presentation={slide({ direction: "from-bottom" })}
        timing={linearTiming({
          durationInFrames: Math.round(fps * 0.6),
          easing: Easing.out(Easing.cubic),
        })}
      />
      <TransitionSeries.Sequence
        name="Episode end card"
        durationInFrames={Math.round(fps * 2.8)}
      >
        <Closing />
      </TransitionSeries.Sequence>
    </TransitionSeries>
  );
}
