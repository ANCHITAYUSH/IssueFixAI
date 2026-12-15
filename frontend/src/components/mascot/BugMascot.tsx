import { motion, useReducedMotion } from "motion/react";

// The mascot can react to application state.
export type MascotMood =
  | "idle"
  | "working"
  | "success"
  | "error";

interface BugMascotProps {
  mood?: MascotMood;
}

export function BugMascot({
  mood = "idle",
}: BugMascotProps) {
  const reduceMotion = useReducedMotion();

  // Change eye colour according to the current mood.
  const eyeColor =
    mood === "error"
      ? "#ff9fc9"
      : mood === "working"
        ? "#ffcf48"
        : "#c7fa72";

  return (
    <motion.div
      className="w-28 shrink-0 sm:w-44"

      // Animate the mascot unless reduced motion is enabled.
      animate={
        reduceMotion
          ? { y: 0 }
          : {
              y: [0, -10, 0],
              rotate: [0, 4, 0],
            }
      }
      transition={{
        duration: 3,
        repeat: reduceMotion ? 0 : Infinity,
        ease: "easeInOut",
      }}
    >
      <svg
        viewBox="0 0 120 125"
        role="img"
        aria-label={`Byte, AI mascot, ${mood}`}
        className="w-full drop-shadow-[0_0_18px_#c4a5ff44]"
      >
        {/* Antennae and legs */}
        <g
          stroke="#c4a5ff"
          strokeWidth="3.5"
          strokeLinecap="round"
        >
          <path
            d="
              M42 25L28 9
              M78 25L92 9
              M20 53L5 43
              M20 74L5 83
              M100 53L115 43
              M100 74L115 83
              M40 102L29 116
              M80 102L91 116
            "
            fill="none"
          />

          {/* Main body */}
          <ellipse
            cx="60"
            cy="67"
            rx="42"
            ry="45"
            fill="#c4a5ff"
          />

          {/* Body separation */}
          <path
            d="M60 24V110"
            stroke="#6e45ae"
            strokeDasharray="4 6"
          />

          {/* Dark face panel */}
          <rect
            x="25"
            y="32"
            width="70"
            height="42"
            rx="18"
            fill="#17131f"
            stroke="#17131f"
          />

          {/* Animated blinking eyes */}
          <motion.g
            style={{
              transformOrigin: "60px 51px",
            }}
            animate={
              reduceMotion
                ? { scaleY: 1 }
                : { scaleY: [1, 1, 0.1, 1, 1] }
            }
            transition={{
              duration: 5,
              repeat: reduceMotion ? 0 : Infinity,
              times: [0, 0.44, 0.46, 0.48, 1],
            }}
          >
            <circle
              cx="44"
              cy="51"
              r="6"
              fill={eyeColor}
              stroke="none"
            />

            <circle
              cx="76"
              cy="51"
              r="6"
              fill={eyeColor}
              stroke="none"
            />
          </motion.g>

          {/* Change facial expression on failure. */}
          <path
            d={
              mood === "error"
                ? "M52 67Q60 60 68 67"
                : "M52 62Q60 69 68 62"
            }
            stroke={eyeColor}
            fill="none"
          />

          {/* Decorative body spots */}
          <circle
            cx="37"
            cy="88"
            r="9"
            fill="#ff9fc9"
            stroke="#17131f"
          />

          <circle
            cx="83"
            cy="88"
            r="9"
            fill="#ffcf48"
            stroke="#17131f"
          />
        </g>

        {/* Decorative sparkle */}
        <path
          d="
            M105 5L109 14L118 18L109 22
            L105 31L101 22L92 18L101 14Z
          "
          fill="#ffcf48"
        />
      </svg>
    </motion.div>
  );
}