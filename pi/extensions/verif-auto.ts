/**
 * Vérification automatique : après chaque write/edit, contrôle rapide de la syntaxe du fichier
 * (JS/MJS/CJS : node --check ; Python : py_compile ; JSON ; shell : bash -n ; CSS : accolades ;
 * HTML : balises mal fermées). En cas d'erreur, le message est ajouté au résultat de l'outil
 * pour que le modèle la corrige tout de suite. Rien n'est ajouté quand tout va bien.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { basename, extname, resolve } from "node:path";

const VOID = new Set(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"]);
const OPTIONAL = new Set(["p", "li", "dt", "dd", "option", "optgroup", "tr", "td", "th", "thead", "tbody", "tfoot", "colgroup", "rb", "rt", "rp", "html", "head", "body"]);

function lineOf(src: string, idx: number) {
	return src.slice(0, idx).split("\n").length;
}

function checkHtml(src: string): string {
	const s = src.replace(/<!--[\s\S]*?-->/g, (m) => m.replace(/[^\n]/g, " "));
	const stack: { tag: string; line: number }[] = [];
	const problems: string[] = [];
	const re = /<(\/?)([a-zA-Z][a-zA-Z0-9-]*)([^>]*?)(\/?)>/g;
	let m: RegExpExecArray | null;
	while ((m = re.exec(s))) {
		const [, close, rawTag, , selfClose] = m;
		const tag = rawTag.toLowerCase();
		if (!close) {
			if (VOID.has(tag) || selfClose) continue;
			stack.push({ tag, line: lineOf(s, m.index) });
			if (tag === "script" || tag === "style") {
				const end = s.toLowerCase().indexOf(`</${tag}`, re.lastIndex);
				if (end < 0) { problems.push(`<${tag}> opened line ${lineOf(s, m.index)} is never closed`); break; }
				re.lastIndex = end;
			}
			continue;
		}
		const i = stack.map((e) => e.tag).lastIndexOf(tag);
		if (i < 0) { problems.push(`stray </${tag}> at line ${lineOf(s, m.index)} (no matching open tag)`); continue; }
		for (const e of stack.splice(i).slice(1)) if (!OPTIONAL.has(e.tag)) problems.push(`<${e.tag}> opened line ${e.line} is not closed before </${tag}> at line ${lineOf(s, m.index)}`);
	}
	for (const e of stack) if (!OPTIONAL.has(e.tag)) problems.push(`<${e.tag}> opened line ${e.line} is never closed`);
	return problems.slice(0, 8).join("\n");
}

function checkCss(src: string): string {
	const s = src.replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, " ")).replace(/"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'/g, (m) => m.replace(/[^\n]/g, " "));
	let depth = 0;
	for (let i = 0; i < s.length; i++) {
		if (s[i] === "{") depth++;
		else if (s[i] === "}") { depth--; if (depth < 0) return `extra "}" at line ${lineOf(s, i)}`; }
	}
	return depth > 0 ? `${depth} "{" never closed (end of file)` : "";
}

export default function (pi: ExtensionAPI) {
	pi.on("tool_result", async (event, ctx) => {
		if ((event.toolName !== "write" && event.toolName !== "edit") || event.isError) return undefined;
		const raw = String((event.input as any)?.path ?? "");
		const p = resolve(ctx.cwd, raw.startsWith("~/") ? homedir() + raw.slice(1) : raw);
		if (!existsSync(p)) return undefined;
		const ext = extname(p).toLowerCase();
		let err = "";
		try {
			if ([".js", ".mjs", ".cjs"].includes(ext)) {
				const r = await pi.exec("node", ["--check", p], { timeout: 15000 });
				if (r.code !== 0) err = (r.stderr || r.stdout).trim();
			} else if (ext === ".py") {
				const r = await pi.exec("python3", ["-m", "py_compile", p], { timeout: 15000 });
				if (r.code !== 0) err = (r.stderr || r.stdout).trim();
			} else if ([".sh", ".bash", ".zsh"].includes(ext)) {
				const r = await pi.exec(ext === ".zsh" ? "zsh" : "bash", ["-n", p], { timeout: 10000 });
				if (r.code !== 0) err = (r.stderr || r.stdout).trim();
			} else if (ext === ".json") {
				JSON.parse(readFileSync(p, "utf8"));
			} else if (ext === ".css") {
				err = checkCss(readFileSync(p, "utf8"));
			} else if (ext === ".html" || ext === ".htm") {
				err = checkHtml(readFileSync(p, "utf8"));
			}
		} catch (e: any) {
			err = String(e?.message ?? e);
		}
		if (!err) return undefined;
		if (ctx.hasUI) ctx.ui.notify(`Vérification : erreur dans ${basename(p)}`, "warning");
		return {
			content: [...(event.content ?? []), { type: "text", text: `\n\nAutomatic check of ${basename(p)} found a problem. Fix it before continuing:\n${err.slice(0, 2000)}` }],
		};
	});
}
