import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Upload, Mic, Square, Loader2, FileAudio } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function HomePage() {
  const [file, setFile] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const navigate = useNavigate();

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile && selectedFile.name.endsWith('.wav')) {
      setFile(selectedFile);
      setError('');
    } else {
      setFile(null);
      setError('Please select a valid .wav file.');
    }
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRecorderRef.current = new MediaRecorder(stream);
      chunksRef.current = [];

      mediaRecorderRef.current.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      mediaRecorderRef.current.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/wav' });
        // Create a File object from blob
        const audioFile = new File([blob], `recording-${Date.now()}.wav`, { type: 'audio/wav' });
        setFile(audioFile);
        stream.getTracks().forEach(track => track.stop());
      };

      mediaRecorderRef.current.start();
      setIsRecording(true);
      setFile(null);
      setError('');
      
      setRecordingTime(0);
      timerRef.current = setInterval(() => {
        setRecordingTime(prev => prev + 1);
      }, 1000);
      
    } catch (err) {
      setError('Microphone access denied or not available.');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      clearInterval(timerRef.current);
    }
  };

  const handleSubmit = async () => {
    if (!file) {
      setError('Please upload or record an audio file first.');
      return;
    }

    setLoading(true);
    setError('');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API_URL}/api/predict`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      // Navigate to results page with data
      navigate('/result', { state: { result: response.data } });
    } catch (err) {
      setError(err.response?.data?.detail || 'An error occurred while analyzing the audio. Ensure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0');
    const s = (seconds % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  return (
    <div className="max-w-2xl mx-auto mt-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div className="text-center mb-12">
        <h1 className="text-4xl md:text-5xl font-black mb-4 bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
          How are you feeling?
        </h1>
        <p className="text-lg text-slate-400">
          Upload a voice note or record right now. Our AI will analyze your vocal 
          cues and provide deep emotional insights.
        </p>
      </div>

      <div className="glass-panel p-8 relative overflow-hidden group">
        {/* Animated background glows */}
        <div className="absolute -inset-24 bg-gradient-to-tr from-indigo-500/10 to-fuchsia-500/10 blur-3xl rounded-full opacity-50 group-hover:opacity-70 transition duration-700 pointer-events-none" />
        
        <div className="relative flex flex-col gap-8">
          
          {/* File Upload Zone */}
          <div className="border-2 border-dashed border-slate-600/50 rounded-2xl p-8 text-center hover:bg-white/5 transition-colors group/upload relative cursor-pointer">
            <input 
              type="file" 
              accept=".wav" 
              onChange={handleFileChange} 
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            />
            <div className="flex flex-col items-center gap-3">
              <div className="w-16 h-16 rounded-full bg-indigo-500/20 text-indigo-400 flex items-center justify-center group-hover/upload:scale-110 transition-transform">
                <Upload size={28} />
              </div>
              <div className="font-medium text-lg">Upload Audio File</div>
              <div className="text-sm text-slate-400">Only .wav files supported up to 10MB</div>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="h-px bg-slate-700 flex-1"></div>
            <div className="text-xs uppercase text-slate-500 font-bold tracking-widest">OR</div>
            <div className="h-px bg-slate-700 flex-1"></div>
          </div>

          {/* Record Zone */}
          <div className="flex flex-col items-center gap-4">
            {isRecording ? (
              <div className="flex flex-col items-center gap-4">
                <div className="text-rose-400 font-mono text-xl tracking-wider font-bold animate-pulse">
                  {formatTime(recordingTime)}
                </div>
                <button 
                  onClick={stopRecording}
                  className="flex items-center gap-2 px-6 py-3 bg-rose-500/20 text-rose-400 hover:bg-rose-500/30 border border-rose-500/50 rounded-full transition-all font-bold tracking-wide"
                >
                  <Square size={20} fill="currentColor" /> Stop Recording
                </button>
              </div>
            ) : (
              <button 
                onClick={startRecording}
                className="flex items-center gap-3 px-8 py-4 bg-white/10 hover:bg-white/20 border border-white/20 rounded-full transition-all font-bold tracking-wide hover:shadow-[0_0_30px_rgba(255,255,255,0.1)] group/btn"
              >
                <div className="relative">
                  <Mic size={24} className="text-white group-hover/btn:scale-110 transition-transform" />
                </div>
                Start Recording
              </button>
            )}
          </div>

          {/* Current File Display */}
          {file && !isRecording && (
            <div className="bg-indigo-500/10 border border-indigo-500/30 p-4 rounded-xl flex items-center justify-between animate-in fade-in zoom-in-95">
              <div className="flex items-center gap-3 overflow-hidden">
                <FileAudio size={24} className="text-indigo-400 shrink-0" />
                <span className="truncate font-medium text-indigo-100">{file.name}</span>
              </div>
              <button onClick={() => setFile(null)} className="text-slate-400 hover:text-white px-3">
                ×
              </button>
            </div>
          )}

          {error && (
            <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-400 text-sm">
              {error}
            </div>
          )}

          <div className="pt-4 border-t border-white/10">
            <button 
              onClick={handleSubmit} 
              disabled={!file || loading || isRecording}
              className="primary-button w-full flex items-center justify-center gap-2 text-lg h-14"
            >
              {loading ? (
                <>
                  <Loader2 className="animate-spin" size={24} />
                  Analyzing Emotion...
                </>
              ) : (
                'Analyze Audio'
              )}
            </button>
          </div>
          
        </div>
      </div>
    </div>
  );
}
