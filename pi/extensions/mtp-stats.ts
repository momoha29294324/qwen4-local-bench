/**
 * Statistiques MTP (prédiction anticipée de llama.cpp) dans la barre d'état de Pi.
 * Après chaque réponse du modèle, lit la fin du log du serveur Qwen4 (~/llm-models/logs/qwen4-*.log),
 * repère les lignes « draft acceptance = … (A accepted / G generated) » et affiche :
 *   MTP 68 % (dernière 72 %) · ×1,68
 * = part des tokens devinés acceptés depuis le début de la session, celle de la dernière requête,
 *   et le nombre moyen de tokens produits par passe (1 + taux, en profondeur 1).
 * Rien ne s'affiche si le serveur n'a pas la MTP ou si aucun log n'est trouvé.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { closeSync, openSync, readdirSync, readSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

const LOGDIR = join(homedir(), "llm-models", "logs");
const LINE = /draft acceptance = ([\d.]+) \(\s*(\d+) accepted \/\s*(\d+) generated\)/g;

function newestLog(): string | null {
	try {
		const files = readdirSync(LOGDIR).filter((f) => /^qwen4-.*\.log$/.test(f)).map((f) => join(LOGDIR, f));
		if (!files.length) return null;
		return files.sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs)[0];
	} catch { return null; }
}

function readFrom(path: string, offset: number): { text: string; end: number } {
	const size = statSync(path).size;
	if (size <= offset) return { text: "", end: size };
	const fd = openSync(path, "r");
	try {
		const buf = Buffer.alloc(size - offset);
		readSync(fd, buf, 0, buf.length, offset);
		return { text: buf.toString("utf8"), end: size };
	} finally { closeSync(fd); }
}

const pct = (a: number, g: number) => (g ? Math.round((100 * a) / g) : 0);

export default function (pi: ExtensionAPI) {
	let file: string | null = null;
	let offset = 0;
	let acc = 0, gen = 0;
	let last: { a: number; g: number } | null = null;

	function reset() {
		file = newestLog();
		offset = file ? statSync(file).size : 0; // on ne compte que cette session
		acc = 0; gen = 0; last = null;
	}

	function update(ctx: any) {
		const f = newestLog();
		if (!f) return;
		if (f !== file) { file = f; offset = 0; } // serveur relancé : nouveau log
		const { text, end } = readFrom(f, offset);
		offset = end;
		for (const m of text.matchAll(LINE)) {
			const a = Number(m[2]), g = Number(m[3]);
			acc += a; gen += g; last = { a, g };
		}
		if (!gen) return;
		const lastTxt = last ? ` (dernière ${pct(last.a, last.g)} %)` : "";
		const mult = (1 + acc / gen).toFixed(2).replace(".", ",");
		ctx.ui.setStatus("mtp-stats", `MTP ${pct(acc, gen)} %${lastTxt} · ×${mult}`);
	}

	pi.on("session_start", async () => { reset(); });
	pi.on("turn_end", async (_e, ctx) => { try { update(ctx); } catch {} });
	pi.on("agent_end", async (_e, ctx) => { try { update(ctx); } catch {} });
}
