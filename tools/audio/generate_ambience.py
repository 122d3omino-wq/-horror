#!/usr/bin/env python3
"""Generate original loop-safe horror music, house ambience and interaction SFX."""
import math, random, struct, wave
from pathlib import Path

RATE = 22050
DURATION = 40.0
ROOT = Path(__file__).resolve().parents[2] / "Anton-Horror" / "audio"
ROOT.mkdir(parents=True, exist_ok=True)
rng = random.Random(231223)
N = int(RATE * DURATION)

def write_wav(name, left, right=None):
    if right is None:
        right = left
    path = ROOT / name
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE)
        frames = bytearray()
        for a,b in zip(left,right):
            frames += struct.pack("<hh", max(-32767,min(32767,int(a*32767))), max(-32767,min(32767,int(b*32767))))
        w.writeframes(frames)
    print(f"Generated {path} ({path.stat().st_size} bytes)")

# A slow, evolving dissonant score. Layered bowed-like tones, detuned
# harmonics, distant music-box notes and occasional low impacts. Original synthesis.
music_l=[]; music_r=[]
drone_notes = [(0.0,41.20),(6.8,43.65),(13.6,38.89),(20.4,46.25),(27.2,41.20),(34.0,36.71)]
bell_notes = [(2.4,392.0),(9.7,311.13),(17.2,369.99),(24.8,293.66),(32.4,349.23),(37.0,415.30)]
impact_times = (7.9, 19.6, 30.8)
for i in range(N):
    t=i/RATE
    fade=min(1.0,t/1.0,(DURATION-t)/1.0)
    slow=0.5+0.5*math.sin(2*math.pi*t/23.0)
    pad_l=pad_r=0.0
    for start,f in drone_notes:
        age=t-start
        if 0.0 <= age < 10.2:
            attack=min(1.0,age/2.4)
            release=math.exp(-max(0.0,age-7.2)*0.43)
            env=attack*release*(0.78+0.22*math.sin(t*0.31+f))
            vibrato=1.0+0.0035*math.sin(t*0.57+f*0.03)
            fundamental=math.sin(2*math.pi*f*vibrato*t)
            second=math.sin(2*math.pi*f*1.414*t+0.7)
            third=math.sin(2*math.pi*f*2.013*t+1.9)
            fifth=math.sin(2*math.pi*f*3.01*t+0.4)
            voice=(0.062*fundamental+0.034*second+0.019*third+0.008*fifth)*env
            pan=0.5+0.5*math.sin(start*0.19+0.8)
            pad_l += voice*(1.0-pan*0.22)
            pad_r += voice*(0.78+pan*0.22)
    # Thin, detuned upper strings slowly swell over the low drone.
    string_env=0.22+0.78*(0.5+0.5*math.sin(2*math.pi*t/13.7+0.8))
    string_freq=82.41+1.8*math.sin(t*0.19)
    strings=(math.sin(2*math.pi*string_freq*t)+0.42*math.sin(2*math.pi*string_freq*1.006*t+0.4))
    strings*=0.025*string_env
    # Sparse metallic notes with inharmonic partials and long decays.
    bell_l=bell_r=0.0
    for start,f in bell_notes:
        age=t-start
        if 0.0 <= age < 5.2:
            env=(1.0-math.exp(-age*18.0))*math.exp(-age*0.72)
            note=(math.sin(2*math.pi*f*age)+0.31*math.sin(2*math.pi*f*2.71*age+0.2)+0.12*math.sin(2*math.pi*f*4.08*age))
            note*=0.026*env
            bell_l += note
            bell_r += note*0.83
    # A quiet, uneven low pulse gives the loop tension without a regular beat.
    pulse=(0.5+0.5*math.sin(2*math.pi*t/6.4+0.3*math.sin(t*.41)))**7
    sub=0.062*math.sin(2*math.pi*32.7*t+0.55*math.sin(t*.17))
    throb=0.028*math.sin(2*math.pi*49.0*t)*pulse
    # Three distant low impacts, softened so they read as a house resonance.
    impact=0.0
    for hit in impact_times:
        age=t-hit
        if 0.0 <= age < 1.1:
            impact += 0.075*math.exp(-age*4.8)*math.sin(2*math.pi*(47.0-8.0*age)*age)
    left=pad_l+strings+bell_l+sub+throb+impact
    right=pad_r+strings*0.91+bell_r+sub*0.97+throb*0.92+impact*0.88
    music_l.append(math.tanh(left*1.65)*fade*0.78)
    music_r.append(math.tanh(right*1.65)*fade*0.78)
write_wav("horror_music.wav",music_l,music_r)

# Original menu theme: softer bell-like notes over a warm, unsettled drone.
MENU_DURATION=32.0
menu_l=[]; menu_r=[]
menu_roots=(55.0,49.0,58.27,46.25)
menu_notes=(392.0,349.23,311.13,369.99,293.66,349.23,415.30,311.13)
menu_events=[(i*2.0,menu_notes[i%len(menu_notes)]) for i in range(16)]
for i in range(int(RATE*MENU_DURATION)):
    t=i/RATE
    root=menu_roots[int(t//8.0)%len(menu_roots)]
    swell=.72+.28*math.sin(2*math.pi*t/19.0)
    pad=(.075*math.sin(2*math.pi*root*t)+.035*math.sin(2*math.pi*root*1.5*t+.4))
    bell_l=bell_r=0.0
    for start,f in menu_events:
        age=t-start
        if 0.0<=age<2.0:
            env=(1.0-math.exp(-age*9.0))*math.exp(-age*1.7)
            tone=math.sin(2*math.pi*f*age)+.24*math.sin(2*math.pi*f*2.01*age+.2)
            note=tone*.075*env
            bell_l+=note
            bell_r+=note*.83
    air=.012*math.sin(2*math.pi*82.4*t+math.sin(t*.21))
    left=math.tanh((pad*swell+bell_l+air)*1.6)*.82
    right=math.tanh((pad*.94*swell+bell_r+air*.91)*1.6)*.82
    menu_l.append(left); menu_r.append(right)
write_wav("menu_music.wav",menu_l,menu_r)

# Original chase cue: 100 BPM pulsing bass, a hard heartbeat and a dissonant
# eight-step motif. Forty beats make the 24-second loop land on the downbeat.
CHASE_DURATION = 24.0
chase_l=[]; chase_r=[]
motif=(110.0,130.81,146.83,110.0,164.81,146.83,130.81,98.0)
bass_roots=(55.0,58.27,49.0,65.41,55.0)
for i in range(int(RATE*CHASE_DURATION)):
    t=i/RATE
    beat_position=t*(100.0/60.0)
    beat=int(beat_position)
    phase=beat_position-beat
    root=bass_roots[(beat//8)%len(bass_roots)]
    bass=(0.105+0.025*math.sin(2*math.pi*t*.17))*math.sin(2*math.pi*root*t)
    sub=0.065*math.sin(2*math.pi*(root*.5)*t+0.15*math.sin(t*2.1))
    kick=0.0
    if beat%4==0:
        kick=0.30*math.exp(-phase*19.0)*math.sin(2*math.pi*(76.0-35.0*phase)*phase*0.6)
    snare=0.0
    if beat%4==2:
        snap=math.sin(2*math.pi*(860.0+80.0*math.sin(t*9.0))*phase)
        rattle=math.sin(2*math.pi*1310.0*t)*math.sin(2*math.pi*47.0*t)
        snare=(snap*.10+rattle*.065)*math.exp(-phase*12.0)
    note=motif[beat%len(motif)]
    note_env=math.exp(-phase*5.5)
    alarm=(math.sin(2*math.pi*note*t)+.43*math.sin(2*math.pi*note*1.5*t+.3))
    alarm*=.055*note_env
    pulse=.035*math.sin(2*math.pi*root*2*t)*(0.5+0.5*math.sin(2*math.pi*beat_position))**5
    left=math.tanh((bass+sub+kick+snare+alarm+pulse)*1.7)*.78
    right=math.tanh((bass*.94+sub+kick*.92+snare*.78+alarm*.88-pulse)*1.7)*.78
    chase_l.append(left); chase_r.append(right)
write_wav("chase_music.wav",chase_l,chase_r)

# House ambience: soft filtered air, low structural resonance, irregular creaks
# and occasional distant knocks. Kept below the score so it does not mask it.
air_l=[]; air_r=[]
lp_l=lp_r=0.0
for i in range(N):
    t=i/RATE
    nl=rng.uniform(-1,1); nr=rng.uniform(-1,1)
    lp_l += .018*(nl-lp_l); lp_r += .018*(nr-lp_r)
    air=0.11*(lp_l+lp_r)+0.028*math.sin(2*math.pi*42.0*t)+0.018*math.sin(2*math.pi*56.0*t+math.sin(t*.13))
    wind=.035*math.sin(2*math.pi*.075*t)*math.sin(2*math.pi*8.2*t)
    creak=0.0
    for start,f in ((6.2,188),(13.8,146),(27.1,212),(35.2,164)):
        age=t-start
        if 0<=age<1.6:
            env=math.sin(math.pi*age/1.6)**1.5
            creak += .035*env*math.sin(2*math.pi*(f+24*math.sin(age*3))*age)
    knock=0.0
    for start in (9.3,23.7,31.4):
        age=t-start
        if 0<=age<.34:
            knock += .055*math.exp(-age*17)*math.sin(2*math.pi*(74+age*95)*age)
    fade=min(1.0,t/.8,(DURATION-t)/.8)
    base=math.tanh((air+wind+creak+knock)*1.7)*fade*.58
    air_l.append(base); air_r.append(base*.93)
write_wav("house_ambience.wav",air_l,air_r)

# Small one-shot cues: low wooden knock and a short, restrained creak.
def sfx(name, seconds, fn):
    count=int(RATE*seconds); a=[]; b=[]
    for i in range(count):
        t=i/RATE; v=fn(t)
        env=min(1.0,t/.012,max(0.0,(seconds-t)/.05))
        a.append(math.tanh(v)*env*.55); b.append(math.tanh(v)*env*.52)
    write_wav(name,a,b)
sfx("wood_knock.wav",.55,lambda t: (math.exp(-t*11)*(.55*math.sin(2*math.pi*68*t)+.18*math.sin(2*math.pi*113*t))))
sfx("door_creak.wav",1.8,lambda t: (math.sin(math.pi*t/1.8)**1.6)*(.25*math.sin(2*math.pi*(92+22*math.sin(t*2))*t)+.08*math.sin(2*math.pi*181*t)))

# Glass/ceramic break cue: a short high clatter followed by lower debris.
def break_glass(t):
    burst=math.exp(-t*14)
    high=0.36*math.sin(2*math.pi*(1700+700*math.exp(-t*9))*t)
    clatter=0.22*math.sin(2*math.pi*(2300+310*t)*t)*math.sin(2*math.pi*37*t)
    debris=0.16*math.sin(2*math.pi*(215-35*t)*t)*math.exp(-t*7)
    return burst*(high+clatter)+debris
sfx("break_glass.wav",0.72,break_glass)

# A duller wooden/metal prop break for furniture and objects.
def break_prop(t):
    impact=math.exp(-t*9)*math.sin(2*math.pi*(98-25*t)*t)
    splinters=0.11*math.sin(2*math.pi*(680+220*t)*t)*math.exp(-t*18)
    return impact*0.8+splinters
sfx("break_prop.wav",0.55,break_prop)
