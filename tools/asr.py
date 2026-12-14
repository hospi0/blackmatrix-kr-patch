# -*- coding: utf-8 -*-
r"""동영상 소리 받아쓰기 (2026-12-14 밤) — work/movie/*.AVI → demucs 목소리 분리 → faster-whisper large-v3 일본어 → work/asr/<이름>.json
  (전프로젝트 규칙: 처음부터 demucs 분리 받아쓰기 · VAD 끔 · 짧은 외침·환청은 번역 때 거름)
  C:\claude\utils\whisper-venv\Scripts\python.exe tools/asr.py"""
import json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'
MOV = os.path.join(ROOT, 'work', 'movie'); SEP = os.path.join(ROOT, 'work', 'sep'); OUT = os.path.join(ROOT, 'work', 'asr')
PROMPT = ('アベル、ドミナ、プリカ、クレージュ、ミシェット、プラハ、ゼロ、ヨハネ、ピリポ、レブロブス、ルピルピ、アンゲルス、'
          'ディアボロス、ブラックマトリクス、白い羽、黒い羽、大邪神、ご主人様、奴隷、ゴルゴダ。')


def main():
    os.makedirs(SEP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    names = sorted(f[:-4] for f in os.listdir(MOV) if f.endswith('.AVI') and f not in ('EPILOGUE.AVI',))
    for n in names:                                    # ① 44.1k 스테레오 → demucs 목소리
        voc = os.path.join(SEP, 'htdemucs', n, 'vocals.wav')
        if os.path.exists(voc): continue
        src = os.path.join(SEP, n + '.wav')
        subprocess.run([FF, '-v', 'error', '-y', '-i', os.path.join(MOV, n + '.AVI'), '-vn', '-ac', '2', '-ar', '44100', src], check=True)
        subprocess.run([sys.executable, '-m', 'demucs', '--two-stems', 'vocals', '-o', SEP, src], check=True, capture_output=True)
        print('분리', n, flush=True)
    from faster_whisper import WhisperModel
    m = WhisperModel('large-v3', device='cuda', compute_type='float16')
    for n in names:
        dst = os.path.join(OUT, n + '.json')
        if os.path.exists(dst): continue
        voc = os.path.join(SEP, 'htdemucs', n, 'vocals.wav'); v16 = os.path.join(SEP, n + '_voc16k.wav')
        subprocess.run([FF, '-v', 'error', '-y', '-i', voc, '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', v16], check=True)
        import wave, numpy as np                                   # av.open 판 차이로 파일 직접 못 엶 → 배열로 넘김
        w = wave.open(v16, 'rb'); a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
        segs, _ = m.transcribe(a, language='ja', beam_size=5, condition_on_previous_text=False, vad_filter=False, initial_prompt=PROMPT, word_timestamps=True)
        segs = [[round(s.start, 2), round(s.end, 2), s.text.strip(), round(s.avg_logprob, 2), round(s.no_speech_prob, 2)] for s in segs]
        json.dump({'name': n, 'segs': segs}, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print('받아쓰기', n, len(segs), flush=True)


if __name__ == '__main__':
    main()
