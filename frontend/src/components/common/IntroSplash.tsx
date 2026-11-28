import React, { useState, useEffect } from 'react';

export const IntroSplash: React.FC<{ onComplete: () => void }> = ({ onComplete }) => {
  const [visible, setVisible] = useState(true);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          clearInterval(timer);
          setTimeout(() => {
            setVisible(false);
            onComplete();
          }, 300);
          return 100;
        }
        return prev + 34; // ~3 steps across ~3 seconds
      });
    }, 900);

    return () => clearInterval(timer);
  }, [onComplete]);

  if (!visible) return null;

  return (
    <div className="fixed inset-0 z-50 bg-white flex flex-col items-center justify-center p-6 text-slate-800 select-none transition-opacity duration-300">
      {/* Brand Icon & Name */}
      <div className="flex flex-col items-center max-w-md w-full text-center">
        <div className="w-14 h-14 rounded-md bg-[#2563EB] flex items-center justify-center text-white font-serif font-black text-2xl shadow-sm border border-blue-400 mb-4">
          H
        </div>
        <div className="flex items-center space-x-2 mb-2">
          <span className="text-2xl font-serif font-black tracking-wider text-slate-900">HUMEEN</span>
          <span className="text-2xl font-serif font-black text-[#2563EB]">OS</span>
        </div>
        <p className="text-slate-600 font-serif text-xs tracking-wide mb-6">
          Enterprise Unified ERP &amp; AI Company Operating System
        </p>

        {/* Progress Bar (3-second initialization) */}
        <div className="w-64 bg-slate-100 rounded-full h-1.5 overflow-hidden mb-3 border border-slate-200">
          <div 
            className="bg-[#2563EB] h-full transition-all duration-700 ease-out"
            style={{ width: `${progress}%` }}
          />
        </div>
        
        <span className="text-[11px] font-mono text-slate-500 uppercase tracking-widest">
          {progress < 40 && 'Initializing Multi-Branch Database...'}
          {progress >= 40 && progress < 80 && 'Loading 18 Enterprise ERP Modules...'}
          {progress >= 80 && 'Ready for Executive Operations'}
        </span>
      </div>
    </div>
  );
};
