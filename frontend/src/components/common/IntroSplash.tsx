import React, { useEffect, useRef, useState } from 'react';

interface IntroSplashProps {
  onComplete: () => void;
}

const SESSION_KEY = 'humeenIntroSeen';

export const IntroSplash: React.FC<IntroSplashProps> = ({ onComplete }) => {
  const [shouldRender, setShouldRender] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false;
    if (sessionStorage.getItem(SESSION_KEY)) return false;
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return false;
    return true;
  });
  const [fading, setFading] = useState(false);
  const [showSkip, setShowSkip] = useState(false);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const finishedRef = useRef(false);

  const finishIntro = () => {
    if (finishedRef.current) return;
    finishedRef.current = true;
    sessionStorage.setItem(SESSION_KEY, '1');
    setFading(true);
    setTimeout(() => {
      setShouldRender(false);
      onComplete();
    }, 350);
  };

  useEffect(() => {
    if (!shouldRender) {
      onComplete();
      return;
    }

    const skipTimer = setTimeout(() => setShowSkip(true), 500);
    const video = videoRef.current;
    if (video) {
      sessionStorage.setItem(SESSION_KEY, '1');
      const playPromise = video.play();
      if (playPromise !== undefined) {
        playPromise.catch(() => {
          finishIntro();
        });
      }
    }

    return () => clearTimeout(skipTimer);
  }, [shouldRender]);

  if (!shouldRender) return null;

  return (
    <div
      className={`fixed inset-0 z-50 bg-[#0002D5] flex items-center justify-center transition-opacity duration-350 ${
        fading ? 'opacity-0 pointer-events-none' : 'opacity-100'
      }`}
    >
      <video
        ref={videoRef}
        src="/intro/Humeen_Intro_Web_1080p.mp4"
        poster="/intro/Humeen_Intro_Poster.png"
        autoPlay
        muted
        playsInline
        preload="auto"
        onPlay={() => sessionStorage.setItem(SESSION_KEY, '1')}
        onEnded={finishIntro}
        onError={finishIntro}
        className="w-full h-full object-contain sm:object-cover"
      />

      {showSkip && (
        <button
          type="button"
          onClick={finishIntro}
          aria-label="Skip intro"
          className="fixed bottom-6 right-6 z-50 px-3.5 py-1.5 rounded-full text-xs font-medium text-white/70 hover:text-white bg-black/20 hover:bg-black/40 backdrop-blur-sm transition-all focus:outline-none focus:ring-2 focus:ring-white/50"
        >
          Skip
        </button>
      )}
    </div>
  );
};
