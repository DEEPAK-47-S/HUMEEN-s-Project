import React, { useState, useEffect, useRef } from 'react';
import {
  Radio,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Languages,
  Sparkles,
  Bot,
  RefreshCw,
  Send,
  CheckCircle2,
  AlertCircle,
  Info,
  Clock,
  Layers,
  ShieldAlert,
} from 'lucide-react';
import api from '../../services/api';
import { FounderSubNav } from '../../components/layout/FounderSubNav';
import { extractErrorMessage } from '../../utils/errors';

export const VoiceAssistantPage: React.FC = () => {
  // Voice states
  const [isRecording, setIsRecording] = useState<boolean>(false);
  const [language, setLanguage] = useState<'ta-IN' | 'en-US'>('en-US');
  const [transcript, setTranscript] = useState<string>('');
  const [interimTranscript, setInterimTranscript] = useState<string>('');
  const [selectedAgent, setSelectedAgent] = useState<string>('founder_orchestrator');

  // AI Response states
  const [agentResponse, setAgentResponse] = useState<string | null>(null);
  const [sendingPrompt, setSendingPrompt] = useState<boolean>(false);
  const [isSpeaking, setIsSpeaking] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Realtime WebRTC Client Secret states
  const [realtimeSecret, setRealtimeSecret] = useState<string | null>(null);
  const [realtimeSessionId, setRealtimeSessionId] = useState<string | null>(null);
  const [realtimeExpiresAt, setRealtimeExpiresAt] = useState<number | null>(null);
  const [realtimeLoading, setRealtimeLoading] = useState<boolean>(false);
  const [webrtcStatus, setWebrtcStatus] = useState<string>('IDLE');

  // Recognition ref
  const recognitionRef = useRef<any>(null);

  useEffect(() => {
    // Check Web Speech API support
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.lang = language;

      recognition.onresult = (event: any) => {
        let finalStr = '';
        let interimStr = '';

        for (let i = event.resultIndex; i < event.results.length; i++) {
          const item = event.results[i];
          if (item.isFinal) {
            finalStr += item[0].transcript;
          } else {
            interimStr += item[0].transcript;
          }
        }

        if (finalStr) {
          setTranscript((prev) => (prev ? `${prev} ${finalStr}` : finalStr));
        }
        setInterimTranscript(interimStr);
      };

      recognition.onerror = (event: any) => {
        console.warn('Speech recognition notice:', event.error);
        if (event.error !== 'no-speech') {
          setError(`Speech recognition notice: ${event.error}`);
        }
        setIsRecording(false);
      };

      recognition.onend = () => {
        setIsRecording(false);
      };

      recognitionRef.current = recognition;
    }

    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {}
      }
    };
  }, [language]);

  const toggleRecording = () => {
    setError(null);
    if (!recognitionRef.current) {
      setError(
        'Web Speech API is not supported in this browser. Please use Google Chrome, Edge, or enter text instructions directly.'
      );
      return;
    }

    if (isRecording) {
      try {
        recognitionRef.current.stop();
      } catch {}
      setIsRecording(false);
    } else {
      try {
        recognitionRef.current.lang = language;
        recognitionRef.current.start();
        setIsRecording(true);
      } catch (err: any) {
        setError(`Microphone activation notice: ${err.message}`);
        setIsRecording(false);
      }
    }
  };

  const handleSendToAgent = async () => {
    const fullText = (transcript + (interimTranscript ? ` ${interimTranscript}` : '')).trim();
    if (!fullText) {
      setError('Please dictate or type an instruction before sending.');
      return;
    }

    setSendingPrompt(true);
    setError(null);
    setAgentResponse(null);

    try {
      const res = await api.post('/ai/chat', {
        agent_id: selectedAgent,
        message: fullText,
      });

      const reply = res.data?.response || 'Specialist completed the task.';
      setAgentResponse(reply);

      // Speak response if browser supports synthesis
      speakResponse(reply);
    } catch (err: any) {
      setError(extractErrorMessage(err, 'Failed to dispatch voice prompt'));
    } finally {
      setSendingPrompt(false);
    }
  };

  const speakResponse = (text: string) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = language;
      utterance.onstart = () => setIsSpeaking(true);
      utterance.onend = () => setIsSpeaking(false);
      utterance.onerror = () => setIsSpeaking(false);
      window.speechSynthesis.speak(utterance);
    }
  };

  const stopSpeaking = () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
    }
  };

  const handleRequestRealtimeSecret = async () => {
    setRealtimeLoading(true);
    setError(null);
    try {
      const res = await api.post('/ai/voice/session');
      setRealtimeSecret(res.data?.client_secret || null);
      setRealtimeSessionId(res.data?.session_id || null);
      setRealtimeExpiresAt(res.data?.expires_at || null);
      setWebrtcStatus('CREDENTIAL_READY');
    } catch (err: any) {
      const detail = extractErrorMessage(err, 'Failed to initialize Realtime voice session');
      setError(detail);
      setWebrtcStatus('FAILED');
    } finally {
      setRealtimeLoading(false);
    }
  };

  const handleTestWebRTCConnection = async () => {
    if (!realtimeSecret) return;
    try {
      setWebrtcStatus('CONNECTING');
      if (typeof RTCPeerConnection === 'undefined') {
        throw new Error('WebRTC (RTCPeerConnection) is not supported in this browser.');
      }
      const pc = new RTCPeerConnection();
      pc.createDataChannel('oai-events');
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      setWebrtcStatus('PEER_CONNECTION_INITIALIZED');
      pc.close();
    } catch (err: any) {
      setError(`WebRTC initialization notice: ${err.message}`);
      setWebrtcStatus('FAILED');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-900 border border-amber-300">
              Browser Voice Prototype (Web Speech API)
            </span>
            <span className="text-xs text-text-subtle font-mono">Bilingual (Tamil & English)</span>
          </div>
          <h1 className="text-2xl font-bold text-text-main mt-1 flex items-center space-x-2">
            <Radio className="w-6 h-6 text-purple-600" />
            <span>Founder Voice Assistant (Browser Speech Prototype)</span>
          </h1>
          <p className="text-sm text-text-muted mt-0.5">
            Client-side browser speech recognition prototype for testing voice input with dispatch to specialist agents.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          {/* Language Selector */}
          <div className="flex items-center bg-white border border-border rounded-lg p-1 text-xs">
            <button
              onClick={() => setLanguage('en-US')}
              className={`px-3 py-1 rounded-md font-semibold transition-colors ${
                language === 'en-US'
                  ? 'bg-purple-600 text-white'
                  : 'text-text-muted hover:text-text-main'
              }`}
            >
              English (en-US)
            </button>
            <button
              onClick={() => setLanguage('ta-IN')}
              className={`px-3 py-1 rounded-md font-semibold transition-colors ${
                language === 'ta-IN'
                  ? 'bg-purple-600 text-white'
                  : 'text-text-muted hover:text-text-main'
              }`}
            >
              தமிழ் (ta-IN)
            </button>
          </div>
        </div>
      </div>

      {/* Shared Sub-Navigation Bar */}
      <FounderSubNav />

      {/* Architecture Disclaimer / Roadmap Notice */}
      <div className="bg-amber-50 border border-amber-300 rounded-xl p-4 shadow-xs">
        <div className="flex items-start space-x-3">
          <Info className="w-5 h-5 text-amber-700 flex-shrink-0 mt-0.5" />
          <div className="space-y-1.5 text-xs text-amber-900">
            <div className="font-bold text-sm">
              Capability Classification: Browser Voice Prototype
            </div>
            <p className="leading-relaxed">
              This module operates using the browser's built-in <code className="bg-amber-200/80 px-1 py-0.5 rounded font-mono">Web Speech API</code> (SpeechRecognition and SpeechSynthesis).
              It is <span className="font-bold">NOT</span> an OpenAI Realtime Voice Agent (`gpt-4o-realtime-preview`). 
              Real-time bidirectional audio streaming via backend WebSockets is an architecture upgrade planned for <span className="font-bold">Phase 5</span>.
            </p>
            <div className="text-[11px] text-amber-800 flex items-center space-x-2 pt-1">
              <span className="font-semibold">• Browser Speech API:</span>
              <span>Active in supported Chromium/WebKit browsers</span>
              <span className="font-semibold">• OpenAI Realtime WebSocket:</span>
              <span className="px-1.5 py-0.2 bg-amber-200 rounded font-mono text-[10px]">ROADMAP / NOT INTEGRATED</span>
            </div>
          </div>
        </div>
      </div>

      {/* Main Voice Studio Canvas */}
      <div className="bg-white border border-border rounded-2xl p-6 sm:p-10 shadow-xs flex flex-col items-center text-center space-y-6">
        {/* Animated Microphone Trigger */}
        <div className="relative">
          {isRecording && (
            <div className="absolute inset-0 rounded-full bg-purple-400 animate-ping opacity-30" />
          )}
          <button
            onClick={toggleRecording}
            className={`relative w-24 h-24 rounded-full flex items-center justify-center transition-all duration-300 shadow-md ${
              isRecording
                ? 'bg-red-500 hover:bg-red-600 text-white scale-105'
                : 'bg-purple-600 hover:bg-purple-700 text-white'
            }`}
          >
            {isRecording ? <MicOff className="w-10 h-10 animate-bounce" /> : <Mic className="w-10 h-10" />}
          </button>
        </div>

        {/* State Label */}
        <div>
          <div className="text-base font-bold text-text-main">
            {isRecording ? 'Listening via Browser Speech API...' : 'Click Microphone to Dictate Prompt'}
          </div>
          <p className="text-xs text-text-muted mt-1">
            {isRecording
              ? `Capturing ${language === 'ta-IN' ? 'Tamil (ta-IN)' : 'English (en-US)'} speech input...`
              : `Selected language: ${language === 'ta-IN' ? 'தமிழ் (ta-IN)' : 'English (en-US)'}`}
          </p>
        </div>

        {/* Live Audio Visualizer Representation */}
        {isRecording && (
          <div className="flex items-center space-x-1.5 h-6">
            <span className="w-1.5 h-3 bg-purple-500 rounded-full animate-pulse" />
            <span className="w-1.5 h-6 bg-purple-600 rounded-full animate-bounce" />
            <span className="w-1.5 h-4 bg-purple-500 rounded-full animate-pulse" />
            <span className="w-1.5 h-5 bg-purple-600 rounded-full animate-bounce" />
            <span className="w-1.5 h-2 bg-purple-500 rounded-full animate-pulse" />
          </div>
        )}

        {/* Target Specialist Selector */}
        <div className="w-full max-w-md flex items-center justify-center space-x-2 text-xs">
          <span className="text-text-subtle font-medium">Target Agent:</span>
          <select
            value={selectedAgent}
            onChange={(e) => setSelectedAgent(e.target.value)}
            className="border border-border rounded-lg px-3 py-1.5 text-xs bg-surface-primary text-text-main font-semibold focus:outline-none focus:ring-2 focus:ring-purple-500/20"
          >
            <option value="founder_orchestrator">founder_orchestrator (Executive)</option>
            <option value="hr_specialist">hr_specialist (HR & Staff)</option>
            <option value="crm_specialist">crm_specialist (Sales & Leads)</option>
            <option value="project_specialist">project_specialist (Projects & Tasks)</option>
          </select>
        </div>

        {/* Transcript Input / Display Area */}
        <div className="w-full max-w-2xl text-left space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold text-text-subtle">
            <span>Voice Transcript / Prompt:</span>
            {transcript && (
              <button
                onClick={() => {
                  setTranscript('');
                  setInterimTranscript('');
                }}
                className="text-text-subtle hover:text-red-600 transition-colors"
              >
                Clear
              </button>
            )}
          </div>

          <textarea
            rows={4}
            value={transcript + (interimTranscript ? ` ${interimTranscript}` : '')}
            onChange={(e) => setTranscript(e.target.value)}
            placeholder="Dictate your prompt or type directly here (e.g. 'Show me pending leads for this week' or 'இன்றைய வருகை விவரங்களை காட்டு')..."
            className="w-full border border-border rounded-xl p-4 text-xs text-text-main bg-surface-primary focus:outline-none focus:ring-2 focus:ring-purple-500/20 font-medium leading-relaxed"
          />

          <div className="flex justify-end">
            <button
              onClick={handleSendToAgent}
              disabled={sendingPrompt || (!transcript.trim() && !interimTranscript.trim())}
              className="inline-flex items-center space-x-2 px-5 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 disabled:bg-gray-200 disabled:text-gray-400 text-white text-xs font-semibold shadow-xs transition-colors"
            >
              {sendingPrompt ? (
                <RefreshCw className="w-4 h-4 animate-spin" />
              ) : (
                <Send className="w-4 h-4" />
              )}
              <span>{sendingPrompt ? 'Dispatching...' : 'Dispatch to Specialist'}</span>
            </button>
          </div>
        </div>

        {/* Error Notification */}
        {error && (
          <div className="w-full max-w-2xl bg-amber-50 border border-amber-200 rounded-xl p-3 text-xs text-amber-800 text-left flex items-start space-x-2">
            <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* Agent Output Canvas */}
        {agentResponse && (
          <div className="w-full max-w-2xl bg-surface-secondary border border-border rounded-xl p-5 text-left space-y-3 shadow-xs">
            <div className="flex items-center justify-between border-b border-border/60 pb-2">
              <div className="flex items-center space-x-2">
                <Bot className="w-4 h-4 text-purple-600" />
                <span className="text-xs font-bold text-text-main">
                  {selectedAgent} Response
                </span>
              </div>
              <div className="flex items-center space-x-2">
                {isSpeaking ? (
                  <button
                    onClick={stopSpeaking}
                    className="inline-flex items-center space-x-1 text-xs text-red-600 hover:text-red-700 font-medium"
                  >
                    <VolumeX className="w-3.5 h-3.5" />
                    <span>Stop Audio</span>
                  </button>
                ) : (
                  <button
                    onClick={() => speakResponse(agentResponse)}
                    className="inline-flex items-center space-x-1 text-xs text-purple-600 hover:text-purple-700 font-medium"
                  >
                    <Volume2 className="w-3.5 h-3.5" />
                    <span>Read Aloud</span>
                  </button>
                )}
              </div>
            </div>

            <div className="text-xs text-text-main whitespace-pre-wrap leading-relaxed">
              {agentResponse}
            </div>
          </div>
        )}
      </div>

      {/* Official OpenAI Realtime Client Secrets API (/v1/realtime/client_secrets) Card */}
      <div className="bg-white border border-border rounded-2xl p-6 shadow-xs space-y-4">
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-purple-100 rounded-xl">
              <Radio className="w-5 h-5 text-purple-600" />
            </div>
            <div className="text-left">
              <h3 className="text-sm font-bold text-text-main">
                OpenAI Realtime Client Secrets Architecture
              </h3>
              <p className="text-xs text-text-muted">
                Official documented endpoint: <code className="bg-surface-secondary px-1 py-0.5 rounded font-mono text-[11px]">POST /v1/realtime/client_secrets</code> for direct browser WebRTC streaming.
              </p>
            </div>
          </div>
          <button
            onClick={handleRequestRealtimeSecret}
            disabled={realtimeLoading}
            className="inline-flex items-center space-x-2 px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 disabled:bg-gray-200 disabled:text-gray-400 text-white text-xs font-semibold shadow-xs transition-colors"
          >
            {realtimeLoading ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            <span>{realtimeLoading ? 'Requesting...' : 'Request Ephemeral Client Secret'}</span>
          </button>
        </div>

        {realtimeSecret ? (
          <div className="bg-surface-secondary border border-border rounded-xl p-4 text-left space-y-2 text-xs">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-text-subtle">Client Secret (Ephemeral Token):</span>
              <span className="font-mono bg-purple-100 text-purple-800 px-2 py-0.5 rounded font-bold">
                {realtimeSecret.substring(0, 10)}•••••••••••••••• (Never exposed master key)
              </span>
            </div>
            {realtimeSessionId && (
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-text-subtle">Session ID:</span>
                <span className="font-mono text-text-main">{realtimeSessionId}</span>
              </div>
            )}
            {realtimeExpiresAt && (
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-text-subtle">Expires At:</span>
                <span className="font-mono text-text-muted">{new Date(realtimeExpiresAt * 1000).toLocaleTimeString()}</span>
              </div>
            )}
            <div className="pt-2 flex items-center justify-between border-t border-border">
              <span className="text-text-subtle text-[11px]">WebRTC Status: <strong className="text-purple-700">{webrtcStatus}</strong></span>
              <button
                onClick={handleTestWebRTCConnection}
                className="px-3 py-1 bg-white border border-border hover:bg-surface-secondary text-xs rounded-lg font-semibold text-text-main shadow-2xs"
              >
                Test WebRTC PeerConnection
              </button>
            </div>
          </div>
        ) : (
          <div className="text-xs text-text-subtle text-left bg-surface-primary border border-border/60 rounded-xl p-3">
            Click &ldquo;Request Ephemeral Client Secret&rdquo; to test the backend-mediated OpenAI Realtime Client Secret creation flow without exposing secrets to client-side code.
          </div>
        )}
      </div>
    </div>
  );
};
