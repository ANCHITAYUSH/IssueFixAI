import { motion } from "motion/react";
import { BugMascot } from "../../components/mascot/BugMascot";
import type { MascotMood } from "../../components/mascot/BugMascot";

interface HeroProps {
  mood?: MascotMood;
}

export function Hero({ mood = "idle" }: HeroProps) {
  return (
    <section className="flex items-center justify-between gap-4 py-6 sm:py-10">

      {/* Animated introduction */}
      <motion.div
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
      >
        <p className="mb-4 text-xs font-extrabold tracking-widest text-lavender">
          THE DEVELOPER'S PLAYGROUND / 001
        </p>

        <h1 className="font-heading text-5xl leading-[1.05] font-black tracking-tighter sm:text-7xl lg:text-8xl">
          Let's hunt
          <br />

          some{" "}

          {/* Funky highlighted word */}
          <motion.span
            initial={{ rotate: 0 }}
            animate={{ rotate: -3 }}
            whileHover={{ rotate: 3 }}
            className="inline-block rounded-sm bg-sunshine px-3 text-ink"
          >
            bugs.
          </motion.span>
        </h1>

        <p className="mt-6 max-w-xl text-sm leading-relaxed text-muted sm:text-lg">
          One issue. One AI squad. Endless curiosity.
          Explore repositories, investigate bugs and
          generate AI-powered code fixes.
        </p>
      </motion.div>

      {/* Interactive mascot */}
      <BugMascot mood={mood} />
    </section>
  );
}