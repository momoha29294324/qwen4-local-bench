/**
 * Délai max pour l'outil bash (2026-12-08) : Pi n'en met aucun par défaut, et une boucle infinie
 * dans un test bloquait l'agent indéfiniment (run cmark I-D2 : 12 min perdues).
 * Sans délai demandé par le modèle : 120 s (comme Claude Code). Délai demandé : respecté jusqu'à 30 min.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const DEFAULT_S = 120;
const MAX_S = 1800;

export default function (pi: ExtensionAPI) {
	pi.on("tool_call", async (event) => {
		if (event.toolName !== "bash") return undefined;
		const input = event.input as { command: string; timeout?: number };
		const t = Number(input.timeout);
		input.timeout = Number.isFinite(t) && t > 0 ? Math.min(t, MAX_S) : DEFAULT_S;
		return undefined;
	});
}
