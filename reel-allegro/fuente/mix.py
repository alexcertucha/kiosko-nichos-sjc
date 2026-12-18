import subprocess, json, re, sys
def measure(inp, filt):
    r = subprocess.run(["ffmpeg","-hide_banner","-i",inp[0]] + (["-i",inp[1]] if len(inp)>1 else []) +
        ["-filter_complex", filt + ",loudnorm=I=%s:TP=-1.5:LRA=11:print_format=json" % TARGET, "-f","null","-"],
        capture_output=True, text=True)
    return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}")+1])
def run(inp, filt, out):
    m = measure(inp, filt)
    ln = ("loudnorm=I=%s:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true"
          % (TARGET, m["input_i"], m["input_tp"], m["input_lra"], m["input_thresh"], m["target_offset"]))
    subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",inp[0]] + (["-i",inp[1]] if len(inp)>1 else []) +
        ["-filter_complex", filt + "," + ln + ",aresample=192000,alimiter=limit=0.75:attack=1:release=60:level=false,aresample=48000", "-c:a","pcm_s16le", out], check=True)
    print(out, "medido:", m["input_i"], "LUFS ->", TARGET)
TARGET = "-14"
run(["music.wav","sfx.wav"], "[0:a]volume=0.85[m];[1:a]volume=0.55[s];[m][s]amix=inputs=2:normalize=0", "mix_musica.wav")
TARGET = "-20"
run(["sfx.wav"], "[0:a]anull", "mix_sfx.wav")
