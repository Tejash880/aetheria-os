"use client";

/**
 * Layer 4 On-Device AI Pose & Form Tracker powered by @mediapipe/tasks-vision (PoseLandmarker Lite).
 * Video frames stay 100% on-device in WebAssembly/WebGL.
 */

export interface Landmark3D {
  x: number;
  y: number;
  z: number;
  visibility?: number;
}

export interface PoseTelemetryFrame {
  angleDeg: number;
  confidence: number;
  framingOk: boolean;
  cue: string;
  cueLevel: "optimal" | "warning" | "neutral";
  repIncremented: boolean;
}

function isLandmarkValid(pt: Landmark3D | undefined): pt is Landmark3D {
  return (
    Boolean(pt) &&
    Number.isFinite(pt!.x) &&
    Number.isFinite(pt!.y) &&
    Number.isFinite(pt!.z)
  );
}

function isInFrame(pt: Landmark3D): boolean {
  return pt.x > 0.03 && pt.x < 0.97 && pt.y > 0.05 && pt.y < 0.97;
}

export function computeJointAngleDeg(a: Landmark3D, b: Landmark3D, c: Landmark3D): number {
  if (!isLandmarkValid(a) || !isLandmarkValid(b) || !isLandmarkValid(c)) return 0;
  const baX = a.x - b.x;
  const baY = a.y - b.y;
  const bcX = c.x - b.x;
  const bcY = c.y - b.y;
  const dot = baX * bcX + baY * bcY;
  const mag = Math.hypot(baX, baY) * Math.hypot(bcX, bcY);
  if (!Number.isFinite(mag) || mag === 0) return 0;
  const cos = Math.max(-1, Math.min(1, dot / mag));
  return Math.round((Math.acos(cos) * 180) / Math.PI);
}

export function evaluateFormFrame(
  landmarks: Landmark3D[],
  mode: "squat_depth" | "elbow_flare" | "back_hinge",
  prevPhase: "up" | "down"
): { frame: PoseTelemetryFrame; nextPhase: "up" | "down" } {
  // MediaPipe 33-landmark indices: 11=L_Shoulder, 13=L_Elbow, 15=L_Wrist, 23=L_Hip, 25=L_Knee, 27=L_Ankle
  const [iA, iB, iC] =
    mode === "squat_depth"
      ? [23, 25, 27]
      : mode === "elbow_flare"
        ? [11, 13, 15]
        : [11, 23, 25];

  const a = landmarks?.[iA];
  const b = landmarks?.[iB];
  const c = landmarks?.[iC];

  if (!isLandmarkValid(a) || !isLandmarkValid(b) || !isLandmarkValid(c)) {
    return {
      nextPhase: prevPhase,
      frame: {
        angleDeg: 0,
        confidence: 0,
        framingOk: false,
        cue: "Step back slightly — full joint chain required before cues activate",
        cueLevel: "neutral",
        repIncremented: false,
      },
    };
  }

  const visA = Number.isFinite(a.visibility) ? (a.visibility as number) : 0;
  const visB = Number.isFinite(b.visibility) ? (b.visibility as number) : 0;
  const visC = Number.isFinite(c.visibility) ? (c.visibility as number) : 0;
  const confidence = Math.max(0, Math.min(1, Math.min(visA, visB, visC)));
  const framingOk = confidence >= 0.65 && isInFrame(a) && isInFrame(b) && isInFrame(c);

  if (!framingOk) {
    return {
      nextPhase: prevPhase,
      frame: {
        angleDeg: 0,
        confidence: Number(confidence.toFixed(2)),
        framingOk: false,
        cue: "Step back slightly — full joint chain required before cues activate",
        cueLevel: "neutral",
        repIncremented: false,
      },
    };
  }

  const angleDeg = computeJointAngleDeg(a, b, c);
  let nextPhase = prevPhase;
  let repIncremented = false;
  let cue = "Controlled tempo — lock joint path";
  let cueLevel: "optimal" | "warning" | "neutral" = "optimal";

  if (mode === "squat_depth") {
    if (angleDeg <= 92 && prevPhase === "up") {
      nextPhase = "down";
      cue = "Depth achieved — drive evenly through midfoot";
    } else if (angleDeg >= 158 && prevPhase === "down") {
      nextPhase = "up";
      repIncremented = true;
      cue = "Clean lockout — rep logged";
    } else if (angleDeg > 95 && angleDeg < 135) {
      cue = "Descend 4–6° deeper to clear parallel";
      cueLevel = "warning";
    }
  } else if (mode === "elbow_flare") {
    if (angleDeg > 78) {
      cue = "Tuck elbows ~45° to protect anterior deltoid";
      cueLevel = "warning";
    } else {
      cue = "Optimal humerus path";
    }
  } else {
    if (angleDeg < 120 && prevPhase === "up") nextPhase = "down";
    if (angleDeg > 165 && prevPhase === "down") {
      nextPhase = "up";
      repIncremented = true;
      cue = "Crisp hip hinge lockout";
    }
  }

  return {
    nextPhase,
    frame: {
      angleDeg,
      confidence: Number(confidence.toFixed(2)),
      framingOk: true,
      cue,
      cueLevel,
      repIncremented,
    },
  };
}
