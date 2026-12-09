/**
 * Vérif Python (2026-12-08, banc) : après chaque write/edit d'un fichier .py, Pi vérifie la syntaxe (ast.parse)
 * et ajoute l'erreur au résultat de l'outil. But : éviter les runs à 0 pour une parenthèse oubliée.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { isAbsolute, join } from "node:path";

const CHECK = "import ast,sys\np=sys.argv[1]\nast.parse(open(p,encoding='utf-8').read(),p)";

export default function (pi: ExtensionAPI) {
	pi.on("tool_result", async (event, ctx) => {
		if (event.toolName !== "write" && event.toolName !== "edit") return undefined;
		if (event.isError) return undefined;
		const raw = (event.input as { path?: string; file_path?: string })?.path ?? (event.input as { file_path?: string })?.file_path;
		if (typeof raw !== "string" || !raw.endsWith(".py")) return undefined;
		const p = isAbsolute(raw) ? raw : join(ctx.cwd, raw);
		const r = await pi.exec("python3", ["-c", CHECK, p], { timeout: 15000, signal: ctx.signal });
		if (r.code === 0) return undefined;
		const lines = (r.stderr || r.stdout || "").trim().split("\n");
		let i = -1; lines.forEach((l, k) => { if (l.trimStart().startsWith('File "')) i = k; });
		const err = (i >= 0 ? lines.slice(i) : lines.slice(-4)).join("\n");
		const note = { type: "text" as const, text: "\n\n[automatic check] WARNING: " + raw + " has a Python syntax error and will not import:\n" + err + "\nFix it before continuing." };
		return { content: [...(event.content ?? []), note] };
	});
}
