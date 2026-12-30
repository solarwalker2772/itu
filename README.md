# J.A.R.V.I.S v4

A personal assistant that runs in your browser. It understands Hinglish and English **by itself, with no AI service and no API key**. It plans your day, opens sites, plays songs, searches the web, answers "who is / what is" questions and can send WhatsApp and Instagram messages for you.

## 1. Quick start (3 minutes)

1. **Run Jarvis**
   - **Windows PC / Mac (best, gives you every feature):** unzip, then double-click `Start-Jarvis.bat` (Windows) or run `./start_jarvis.sh` (Mac/Linux). Python 3 must be installed (tick "Add to PATH" on Windows). Chrome opens at `http://localhost:8765`. Open Jarvis from this window, not by double-clicking `index.html`.
   - **Android tablet or phone, or no Python:** upload this folder to GitHub Pages or Netlify, open the https link in Chrome, menu → *Install app*.
2. Allow the microphone when Chrome asks, then say **"Hey Jarvis"** (or tap the glowing orb). Nothing else to set up.
3. Try: "Jarvis, open YouTube".

**Why it opens pages by itself:** with the helper running, Jarvis opens links straight in your browser. Without the helper (tablet, GitHub), Chrome may block the new tab the first time. Click the pop-up icon in the address bar and choose *Always allow*, then it works hands-free.

If the mic says blocked: click the lock icon left of the address bar → Microphone → Allow → reload. Say "fix mic" and Jarvis shows the same steps.

## 1b. Voice, and how Jarvis wakes and sleeps

- **Voice:** the default is the free device voice. It is unlimited and starts instantly, with no key and no daily limit. It sounds best in **Microsoft Edge**, which usually has "Natural" voices installed (for example Prabhat or Neerja for India). Jarvis picks the best one it finds, and you can choose another in Settings. In Chrome the choice is plainer. The Gemini voice sounds more human but has a small free daily limit, so it is optional (Settings → Voice engine). If its limit runs out, Jarvis switches to the free voice by itself.
- **Always listening, otherwise asleep:** while idle Jarvis only waits for its name and ignores everything else. Say **"Jarvis, add targets gym and study"** in one sentence and it wakes, does it and answers. For a follow-up you can speak without the name. After you stop talking it goes back to sleep (12 seconds by default; change it in Settings → *Go back to sleep after*). Say just "Hey Jarvis" to wake it and wait.

## 2. What you can say (Hinglish is fine)

Jarvis works out what you mean from the words, so you do not need exact phrases. It tolerates misheard names ("yutube", "whatsap") and Hindi script.

- **Open:** "open YouTube", "youtube kholo", "mujhe WhatsApp kholna hai", "instagram chalao", "netflix", "यूट्यूब खोलो"
- **Play:** "play despacito", "arijit singh ke gaane chalao", "tum hi ho gaana lagao", "play lofi on Spotify". It opens the results and you pick the first one, because no website lets a page press play for you.
- **Search:** "search best laptops under 50000", "search cats on YouTube", "best pizza near me search karo", "dhundo python tutorial"
- **Directions and shopping:** "directions to India Gate", "India Gate ka raasta batao", "buy headphones", "headphones kharidna hai"
- **Questions:** "who is APJ Abdul Kalam", "taj mahal kya hai", "tell me about black holes", "elon musk ke baare mein batao". Jarvis reads a short answer from Wikipedia and gives you a button for the full page. "How to…" questions open a Google search.
- **Your day:** "mera din plan karo", "add targets gym, study aur report likhna", "remind me in 20 minutes", "schedule meeting at 6 PM", "set a timer for 10 minutes", "aaj ke targets batao"
- **Info:** "what time is it", "weather kaisa hai", "latest news batao", "5 plus 3"
- **Messages:** "Rahul ko WhatsApp karo saying kal milte hain" → Jarvis reads it back, you say **confirm** / "haan bhej do". "Tony ko Instagram pe message karo saying hello" (needs the helper).
- **Computer (needs the helper):** "open notepad", "volume up", "lock the screen"
- **Chat:** "hi", "kya haal hai", "I am bored", "tell me something", "repeat", "thanks"
- If it does not understand, it asks "Kya main Google pe search karun?" and you say **haan**. If you say just "open" or "play", it asks what you mean.
- "Stop" / "ruko" interrupts Jarvis while it is speaking. "Go to sleep" puts it on standby.

Save contacts first: say "add contact Rahul 9876543210", or use the **CONTACTS** button (add an Instagram username there too).

## 3. The floating panel ("like Gemini")

Click **PANEL** once. A small always-on-top Jarvis window opens with the orb, a live caption, a text box and a mic. Keep Jarvis open in a tab (pinned is best) and the panel follows you across apps. Settings → *Open the floating panel automatically* opens it on your first click each session.

Needs desktop Chrome or Edge 116+. Browsers do not allow a web page to open this window without one click.

## 4. Start automatically and stay in the background

Open Jarvis, then in Chrome: menu → *Cast, save and share* → *Install page as app*. Next open `chrome://apps`, right-click Jarvis → tick **Start app when you sign in**. On Windows you can also put a shortcut to `Start-Jarvis.bat` in `shell:startup`. Click **STAY AWAKE** in the app to keep the screen from sleeping.

Keep the Jarvis window open (minimised is fine). A website cannot listen while it is closed.

## 5. WhatsApp and Instagram automation

Run the helper (`Start-Jarvis.bat`). It is a small Python program on your own computer, with no extra installs.

- Every message needs your **confirm** first. You can turn this off in Settings, but I do not recommend it: a misheard name would send the message to the wrong person.
- The helper presses Enter only after checking that a WhatsApp or Instagram window is in front. If it cannot check, it leaves the text typed and tells you.
- Keep your hands off the keyboard for about 5 to 15 seconds while it types.
- Instagram sending uses the clipboard, so whatever you had copied is replaced.
- You must already be logged in to WhatsApp / Instagram on that computer.
- Security: the helper listens only on 127.0.0.1, needs a random per-run token and checks the Host and Origin of every request.

## 6. Android tablet

Works as an installed app: text and voice chat, the new interface, targets, reminders, web search, weather and news. WhatsApp and Instagram open the chat with your message filled in and you tap Send (Android does not let a web page press buttons in other apps).

Android Chrome cannot listen with the screen off or from inside another app, so "Hey Jarvis" works while Jarvis is on screen. Use **STAY AWAKE** and dock the tablet. A true always-listening Android app needs a native app, which is a separate project.

## 7. Offline

Without internet you still get: targets, schedule, timers, notes, contacts, calculator, planning, small talk in Hinglish and English, and the interface. Opening sites, search, Wikipedia answers, weather and news need internet. Typing always works offline.

**About listening:** turning your voice into text is done by Chrome or Edge itself, and those browsers send the audio to their own speech service, so voice needs internet. Jarvis' own part (understanding the words and acting on them) runs entirely on your device. If you want a fully offline microphone too, that needs a large speech model download and is a separate piece of work.

## 8. Privacy

Your data (targets, notes, contacts) stays in this browser. Jarvis' understanding runs on your device. What leaves your device: the audio your browser sends to its own speech service, the pages you ask Jarvis to open, Wikipedia lookups for "who is" questions (only the topic words), and weather and news requests. Do not share a copy of the browser profile.

**Optional Gemini:** *Settings → Optional · Gemini AI* lets you paste a free key from aistudio.google.com/apikey and switch on Gemini chat. It is off by default and Jarvis never calls Gemini unless you turn it on.

## 9. If something does not work

| Problem | Fix |
|---|---|
| It opened nothing | Chrome blocked the new tab. Click the pop-up icon in the address bar → *Always allow*, or run the helper (`Start-Jarvis.bat`), which opens links directly. |
| It misunderstood a command | Say it more plainly, for example "open YouTube" or "play kesariya". Jarvis then asks about anything unclear instead of guessing. |
| "Who is…" does not answer | It needs internet and reaches Wikipedia. If Wikipedia is blocked on your network, it opens a Google search instead. |
| Voice sounds robotic | Use **Edge** for the best free voices, or pick a "Natural" voice in Settings → Device voice. |
| Optional Gemini: TEST AI red | 400/403 = key wrong; 404 = change the model name; 429 = free limit reached. |
| Jarvis does not hear "Hey Jarvis" | Chrome only. Check the mic icon in the address bar. Try tapping the orb. Set *You speak* to Hinglish or English. |
| Messages do not send | Check the green **HELPER LINKED** pill. On Mac, allow Terminal under System Settings → Privacy → Accessibility. |
| Old version shows | Hard refresh (Ctrl+Shift+R) once so the app update installs. |

## 10. Tested vs not tested

Tested in this build, with no Gemini key at all: 58 typed commands in Hinglish and English (open, play, search, directions, shopping, questions, targets, timers, math, small talk, follow-up questions and the "Google search?" confirm), Hindi-script commands, wake-by-name and go-back-to-sleep (with a simulated speech recognizer), the confirm-and-send flow for WhatsApp and Instagram against the helper in dry-run mode, the helper's security checks, the floating panel, and the layout at desktop, tablet and phone sizes. Wikipedia answers were tested against a **simulated** Wikipedia.

**Not tested** (needs your real devices): the real Wikipedia lookups, a real microphone and wake-word recognition, real typing into WhatsApp and Instagram on Windows or Mac, voice quality, and Android install.
