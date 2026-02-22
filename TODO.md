- caching results like metadata (things which dont change usally)
- adding confirm bool to destructive actions
- authentication on server startup?
- extensive use of pydantiv for data validation
- logging and observability for debugging the server
- create skills for Claude desktop? (idk what this is right now, but gives an agent context about codesphere)
- implement context-augumented pattern (dont return simple strings but a ModelContext object)
    - Reduced Hallucination: You guide the LLM's interpretation.
    - Token Efficiency: You can truncate the raw data but keep the "Analysis" summary complete.
    - Implicit Guidance: You are essentially giving the agent a "private briefing" along with the data.
- better implementation of tools and resources -> tools for Action and resources for description
- if using any logs tool, is there a possibility to generate a shorter response instad of dumping a huge payload of logs into context (-> prevent context dilusion)
- schema mapping resource: Is it possible to map some e.g. aws configurations to codesphere configurations? might be helpful so that the agent knows how to migrate.
- implement simulation & sampling loop t prevent try & error workflows of agents


#### advanced and not fully discovered ideas
- creating a local "discovery verctor data base" which holds information and can get queried. This might be a good solution for very complex landscape projects?
    - the mcp server needs a embedded vector database (LanceDB)
    - local embeddings model (sentence-transformers/all-MiniLM-L6-v2)
    - project ingestion tool
        - gather metadata (filepath, language detection, keywords)
        - programminglanguage aware chunking (chunk per code block?) -> chonkie code splitter, but automatic language detection might be resource intense
        - doc-string extraction for code blocks to include it to metadata
        - how the user would know about the progress of the ingestion?
        - .mcpignore file must exclude noisy files (node_modules, .codesphere-internal/)
- graphRAG? -> how can the model access the code which matters the most to the context instead of searching the codebase via regex + evalueting? how we can deal wtih "data drift" (files changed, functions get renamed, ...)