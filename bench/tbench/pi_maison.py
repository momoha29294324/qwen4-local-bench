"""Agent Pi « maison » pour Harbor (2026-12-09) : le Pi officiel + les extensions du Pi quotidien de Mohamed
qui ont un sens hors interactif (verif-auto : syntaxe après chaque write/edit ; delai-bash : délai bash 120 s par défaut).
Les fichiers .ts de ./extensions sont copiés dans <agent-dir>/extensions du conteneur, que Pi charge tout seul."""
from pathlib import Path
from harbor.agents.installed.pi import Pi, _REMOTE_PI_CONFIG_DIR

class PiMaison(Pi):
    EXT_DIR = Path(__file__).resolve().parent / "extensions"

    async def run(self, instruction, environment, context):
        await self._ensure_config_dir(environment)
        d = (_REMOTE_PI_CONFIG_DIR / "extensions").as_posix()
        await self.exec_as_agent(environment, command=f"mkdir -p {d}")
        for f in sorted(self.EXT_DIR.glob("*.ts")):
            await self._upload_config_text(environment, content=f.read_text(encoding="utf-8"),
                                           remote_path=f"{d}/{f.name}", filename=f.name)
        return await super().run(instruction, environment, context)
