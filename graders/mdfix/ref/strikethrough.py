from markdown.extensions import Extension
from markdown.inlinepatterns import SimpleTagInlineProcessor

class StrikethroughExtension(Extension):
    def extendMarkdown(self, md):
        md.inlinePatterns.register(SimpleTagInlineProcessor(r'(~{2})(.+?)\1', 'del'), 'strikethrough', 65)

def makeExtension(**kwargs):
    return StrikethroughExtension(**kwargs)
