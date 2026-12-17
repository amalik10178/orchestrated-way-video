import { Composition } from "remotion";
import { Episode26Showcase } from "./Composition";

export function RemotionRoot() {
  return (
    <Composition
      id="Episode26Showcase"
      component={Episode26Showcase}
      width={1920}
      height={1080}
      fps={60}
      durationInFrames={1146}
    />
  );
}
