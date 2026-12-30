# Demo video: shooting plan

The plan the demo was filmed from: one video for the blog, under three minutes,
as a local MP4 file because links to video sites are rejected. The finished
video (`blog/saathi_demo.mp4`, 2 min 30 s) follows the same order. Where it
differs, the caption in the blog says so.

## Before filming

- Wearable charged and running from power banks, gateway on the
  laptop, dashboard open and readable from where the camera stands.
- Route marked with tape: a start mark, 8 to 10 m with one turn, and a
  staircase of one flight close by.
- `--rise` set for that staircase, and `--forward-deg -115` for the mount.
- Two people are best: one wears SAATHI, one films. Alone, the phone goes on
  a stand or is propped on a chair for each shot, and the laptop screen is
  recorded instead of filmed.
- Phone held sideways, 1080p, in a lit corridor. The OLED is small: film it
  from 20 to 30 cm, and lock the exposure so the display does not bloom.
- Record the laptop screen for the whole session
  (`Ctrl+Alt+Shift+R` on Ubuntu starts and stops a screen recording).
- Say nothing while filming; the text below goes on as captions afterwards.

## Shots

| # | Length | What the camera sees | Caption |
|---|---|---|---|
| 1 | 10 s | The worn system: boot unit, wrist unit, then the laptop with the gateway | SAATHI: indoor tracking and man-down alarm for firefighters, on the MYOSA Mini kit |
| 2 | 10 s | Close-up of the boards and their connections | MPU6050 and BMP180 on the boot. APDS9960, OLED and the MYOSA motherboard on the wrist |
| 3 | 10 s | Wearer standing on the start mark; OLED goes from HOLD STILL to 0.0m F+0 | Three seconds of standing still set the starting point. No GPS, no beacons |
| 4 | 25 s | Wearer walks the route; cut between the OLED distance and the dashboard track | Position from the foot sensor alone: every step resets the velocity error |
| 5 | 25 s | Wearer holds the button, OLED arrow appears; follow the arrow back to the mark, NEAR START | Back to the exit: an arrow to each breadcrumb, on the wrist |
| 6 | 25 s | Up one flight, pause on the landing, OLED goes to F+1; back down to F+0 | Floors: counted from the stairs, confirmed by the barometer |
| 7 | 30 s | Wearer stops moving. Speed up the wait. Pre-alarm beeps at 20 s; a gloved swipe cancels it | Man-down: pre-alarm after 20 s without movement. A gloved swipe cancels it |
| 8 | 20 s | Still again; full alarm at 30 s; walking does not stop it; three-second hold resets. Dashboard shows ALARM | Full alarm at 30 s. It stays on until it is reset on purpose, and the command station is told |
| 9 | 15 s | Three-second hold, MAYDAY? prompt, swipe to confirm; dashboard shows MAYDAY | Manual Mayday, with a confirmation so a resting glove cannot send one |
| 10 | 10 s | Pull the IMU cable: FAULT on the OLED, no alarm; plug back, recovers | A disconnected sensor is a fault, never a motionless firefighter |
| 11 | 5 s | The worn system again | Team, institute, mentor, repository address |

Total about 3 minutes before trimming. Shots 7 and 8 contain long waits; speed
those parts up four to eight times and keep the alarm itself at normal speed
with its sound.

## Editing

- Any editor will do. On Ubuntu: `sudo apt install -y kdenlive`.
- Captions as plain white text on a dark bar, on screen long enough to read
  twice.
- Keep the real sound for the buzzer in shots 7 to 9; no music over it.
- Export H.264 MP4, 1080p, aim for under 50 MB so the repository stays
  light. If it is larger:

      ffmpeg -i saathi_demo_full.mp4 -vcodec libx264 -crf 28 -preset slow -acodec aac -b:a 96k blog/saathi_demo.mp4

- Watch the result once from the blog page itself before submitting.

## Photos in the same session

For the blog: `saathi_cover.jpg` (the worn system), `saathi_boot_unit.jpg`,
`saathi_wrist_worn.jpg` and `saathi_oled_status.jpg`.
Lowercase names, no spaces.
