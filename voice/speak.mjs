// node speak.mjs lines.json: says each line out loud. lines.json: [["out.wav", "what Rick said"], ...]
// The voice is Kokoro, a small open model. It runs on this computer, and nothing Rick said is sent anywhere.
import fs from "node:fs";
import { KokoroTTS, TextSplitterStream } from "kokoro-js";

const VOICE = "am_michael", SPEED = 1.1;
const LONGEST = 250;                   // letters in one breath: much more and it cuts the end off
// Leave it at fp32. The half-size fp16 gives broken sound on about every third line.
const tts = await KokoroTTS.from_pretrained("onnx-community/Kokoro-82M-v1.0-ONNX", { dtype: "fp32", device: "cpu" });

for (const [out, words] of JSON.parse(fs.readFileSync(process.argv[2], "utf8"))) {
  const sentences = new TextSplitterStream(), breaths = [""];
  sentences.push(words.replace(/\$(\d{1,3})(\d{3})\b/g, "$$$1,$2")); // it reads $4512 as "45 dollars 12", and $4,512 correctly
  for (const sentence of sentences) {
    if (breaths.at(-1) && breaths.at(-1).length + sentence.length > LONGEST) breaths.push("");
    breaths.push(`${breaths.pop()} ${sentence}`.trim());
  }
  const said = [];
  for (const breath of breaths) said.push(await tts.generate(breath, { voice: VOICE, speed: SPEED }));
  const whole = said[0];
  const sound = said.flatMap((part) => [...part.audio]);
  const loudest = sound.reduce((most, v) => Math.max(most, Math.abs(v)), 0.01);
  whole.audio = Float32Array.from(sound, (v) => (v / loudest) * 0.9);
  await whole.save(out);
}
