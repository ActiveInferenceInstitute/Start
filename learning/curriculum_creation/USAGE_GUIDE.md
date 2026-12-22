# Curriculum Creation Usage Guide

This guide provides step-by-step instructions for using the Active Inference curriculum creation scripts, from initial setup to final output generation.

The supported interface is the installed `start-curriculum` command. It is
the single orchestration entrypoint for all stages and emits stable exit codes,
JSON summaries, resumable run manifests, and dry-run/cost-estimate plans:

```bash
uv run start-curriculum --non-interactive --stages domain-research entity-research \
  --domains biochemistry --entities karl_friston --json
uv run start-curriculum --non-interactive --stages curriculum visualizations translations \
  --run-id example-001 --resume --json
```

The numbered scripts remain import-compatible wrappers only. Use the canonical
command above for new runs; their old names are retained so existing local
automation can migrate incrementally.

## Quick Start

### 1. Prerequisites
Ensure you have the following:
- Python 3.11+ installed (3.12 is the project default)
- API keys for Perplexity and OpenRouter
- Input data files in the correct structure

### 2. Environment Setup
```bash
# Clone the repository and navigate to the project
cd /path/to/start

# Install dependencies
uv sync --all-extras --dev

# Set up environment variables
export PERPLEXITY_API_KEY="your-perplexity-api-key"
export OPENROUTER_API_KEY="your-openrouter-api-key"

# Optional overrides shown with the built-in defaults
export PERPLEXITY_MODEL="perplexity/sonar"
export OPENROUTER_MODEL="anthropic/claude-sonnet-4.6"
```

### 3. Prepare Input Data
Research targets are configuration-driven. Edit the YAML files in
`data/config/` to define what the pipeline processes:

```
data/config/
├── domains.yaml     # Domain targets (name, description, category, priority, keywords)
├── entities.yaml    # Entity/audience targets (name, description, category, priority)
└── languages.yaml   # Translation targets and script mappings
```

Foundation material for offline runs lives under `data/domain_research/`
(e.g., `Synthetic_FEP-ActInf.md`); it is explicitly synthetic and is never
treated as live evidence.

**Domain Files** should contain:
- Comprehensive domain descriptions
- Key concepts and methodologies
- Professional backgrounds and requirements
- Current challenges and opportunities

**Entity Files** should contain:
- Target audience descriptions
- Learning preferences and goals
- Background knowledge and expertise
- Specific use cases and applications

## Step-by-Step Workflow

### Step 1: Domain Research
Analyze domain characteristics and generate domain-specific curriculum foundations.

```bash
cd learning/curriculum_creation
uv run start-curriculum --non-interactive --stages domain-research
```

**What it does**:
- Reads domain files from `data/domain_research/`
- Uses Perplexity API for online research and analysis
- Generates comprehensive domain analysis reports
- Creates initial curriculum structures tailored to each domain
- Saves results to `data/domain_research/`

**Expected outputs**:
```
data/domain_research/
├── Synthetic_Neuroscience_research_20240315_143022.json
├── Synthetic_Neuroscience_research_20240315_143022.md
├── Synthetic_MachineLearning_research_20240315_143155.json
└── Synthetic_MachineLearning_research_20240315_143155.md
```

**Monitoring progress**:
- Check logs for processing status
- Verify JSON files contain structured data
- Review Markdown files for readability

### Step 2: Entity Research
Analyze target audiences to create personalized curriculum recommendations.

```bash
uv run start-curriculum --non-interactive --stages entity-research
```

**What it does**:
- Reads entity files from `data/audience_research/`
- Analyzes audience characteristics and learning needs
- Generates personalized curriculum recommendations
- Saves audience research to `data/audience_research/`

**Expected outputs**:
```
data/audience_research/
├── data_scientist_research_20240315.json
└── neuroscientist_research_20240315.json
```

**Key features analyzed**:
- Educational background and expertise
- Learning preferences and cognitive style
- Existing knowledge connections to Active Inference
- Optimal learning pathways and strategies

### Step 3: Curriculum Generation
Convert research reports into comprehensive Active Inference curricula.

```bash
uv run start-curriculum --non-interactive --stages curriculum
```

**What it does**:
- Processes research files from both domain and audience research
- Uses OpenRouter API for high-quality content generation
- Creates modular curriculum sections with detailed content
- Generates complete curriculum packages
- Saves curricula to `data/written_curriculums/`

**Expected outputs**:
```
data/written_curriculums/
├── data_scientist/
│   ├── background_analysis_20240315_150322.md
│   ├── learning_strategy_20240315_150422.md
│   ├── curriculum_recommendations_20240315_150522.md
│   ├── complete_curriculum_20240315_150622.md
│   └── complete_curriculum_20240315_150622.json
└── neuroscientist/
    ├── background_analysis_20240315_150722.md
    ├── learning_strategy_20240315_150822.md
    ├── curriculum_recommendations_20240315_150922.md
    ├── complete_curriculum_20240315_151022.md
    └── complete_curriculum_20240315_151022.json
```

**Content structure**:
Each curriculum includes:
- Domain-specific introduction and motivation
- Conceptual foundations with relevant analogies
- Technical framework adapted to audience
- Practical applications and use cases
- Advanced topics and future directions

### Step 4: Visualization Generation
Create PNG charts and Mermaid diagrams to visualize curriculum structure and metrics.

```bash
uv run start-curriculum --non-interactive --stages visualizations
```

**Advanced usage**:
```bash
# Custom input/output directories
uv run start-curriculum --non-interactive --stages visualizations \
  --curriculum-dir /path/to/curricula --visualizations-dir /path/to/visualizations

# Using default data directories
uv run start-curriculum --non-interactive --stages visualizations
```

**What it does**:
- Analyzes curriculum content for metrics and structure
- Generates comprehensive PNG charts using matplotlib/seaborn
- Creates Mermaid diagrams for learning flow visualization
- Produces JSON files with detailed metrics data
- Saves visualizations to `data/visualizations/`

**Expected outputs**:
```
data/visualizations/
├── charts/curriculum_metrics.png      # Deterministic metrics summary
├── diagrams/curriculum_structure.mmd  # Overall curriculum structure
├── diagrams/<stable-item-id>_flow.mmd # Stable-ID learning flow diagram
├── metrics/curriculum_metrics.json    # Structured metrics data
└── visualization_manifest.json        # Input/output hashes and limits
```

**Visualization features**:
- **Metrics Charts**: Word counts, section analysis, technical content distribution
- **Flow Diagrams**: Learning progression paths with milestones
- **Structure Diagrams**: Overall curriculum organization and relationships
- **Analytics Data**: Detailed JSON metrics for further analysis

### Step 5: Translation
Translate curricula into multiple configured languages.

```bash
uv run start-curriculum --non-interactive --stages translations
```

**Advanced usage**:
```bash
# Translate specific languages only
uv run start-curriculum --non-interactive --stages translations --languages Spanish French German

# Custom input/output directories
uv run start-curriculum --non-interactive --stages translations \
  --curriculum-dir /path/to/curricula --translation-dir /path/to/translations

# Combine options
uv run start-curriculum --non-interactive --stages translations \
  --curriculum-dir custom_curricula --translation-dir custom_translations --languages Chinese Arabic Hindi
```

**What it does**:
- Loads target languages from `data/config/languages.yaml`
- Validates requested languages against available options
- Uses OpenRouter API for high-quality translation
- Applies proper script mappings and cultural adaptations
- Saves translated curricula to `data/translated_curriculums/`

**Expected outputs**:
```
data/translated_curriculums/
├── chinese/
│   ├── data_scientist_curriculum_chinese_20240315_160122.md
│   └── neuroscientist_curriculum_chinese_20240315_160222.md
├── spanish/
│   ├── data_scientist_curriculum_spanish_20240315_160322.md
│   └── neuroscientist_curriculum_spanish_20240315_160422.md
└── french/
    ├── data_scientist_curriculum_french_20240315_160522.md
    └── neuroscientist_curriculum_french_20240315_160622.md
```

## Configuration

### Language Configuration
Edit `data/config/languages.yaml` to customize target languages:

```yaml
target_languages:
  - Chinese      # Simplified Chinese by default
  - Spanish      # Standard Spanish
  - Arabic       # Modern Standard Arabic
  - Hindi        # Devanagari script
  - French       # Standard French
  - Japanese     # Standard Japanese
  - German       # Standard German
  - Russian      # Cyrillic script
  - Portuguese   # Standard Portuguese
  - Swahili      # Standard Swahili
  - Tagalog      # Standard Tagalog

script_mappings:
  Arabic: "Modern Standard Arabic"
  Chinese: "Simplified Chinese"
  Hindi: "Devanagari"
  Japanese: "Standard Japanese"
  # ... additional mappings
```

### Prompt Customization
Customize generation prompts in `data/prompts/`:

**research_domain_analysis.md**: Controls domain analysis depth and focus
**research_domain_curriculum.md**: Shapes curriculum structure and content
**research_entity.md**: Defines audience analysis approach
**curriculum_section.md**: Templates for individual curriculum sections
**translation.md**: Translation quality and cultural adaptation guidelines

### Model Configuration
For non-interactive runs, `--perplexity-model` and `--openrouter-model`
override the exported values above. Remove old exports to select the
built-in defaults. Use the full `provider/model` ID for Perplexity
Agent API research. See [model selection](../../docs/reference/environment.md#model-selection)
for current IDs and compatibility with custom endpoints.

## Monitoring and Debugging

### Progress Monitoring
All scripts provide detailed logging:

```bash
# Run with verbose output
uv run start-curriculum --non-interactive --stages domain-research 2>&1 | tee domain_research.log

# Monitor in real-time
tail -f domain_research.log
```

### Common Success Indicators

**Domain Research**:
- ✅ "Found N domain files to process"
- ✅ "Successfully processed: {domain_name}"
- ✅ "Domain analysis completed: N/N successful"

**Entity Research**:
- ✅ "Found N entity files to process"
- ✅ "Successfully processed: {entity_name}"
- ✅ "Entity research completed: N/N successful"

**Curriculum Generation**:
- ✅ "Processing N audience research files"
- ✅ "Processing N domain research files"
- ✅ "Successfully processed: {research_file}"
- ✅ "Generated curricula saved to: {output_dir}"

**Visualization**:
- ✅ "Found N curricula to visualize"
- ✅ "Created metrics chart: {path}"
- ✅ "Created structure diagram: {path}"
- ✅ "Visualization generation completed successfully"

**Translation**:
- ✅ "Target languages: {language_list}"
- ✅ "Successful translations: N"
- ✅ "Translated curricula saved to: {output_dir}"

### Error Troubleshooting

The curriculum creation scripts now provide enhanced error handling and validation:

**Configuration Errors**:
```
Error: "Domains configuration file not found"
Solution: The script will show you exactly what structure is needed:
  domains:
    - name: example_domain
      description: Example domain description
      category: general
      keywords: [keyword1, keyword2]
      priority: medium
```

**API Connection Issues**:
```
Error: "PERPLEXITY_API_KEY appears to be invalid (too short)"
Solution: Check your API key format - it should be at least 10 characters
Also ensure environment variables are properly set:
export PERPLEXITY_API_KEY="your-key-here"
export OPENROUTER_API_KEY="your-key-here"
```

**Content Validation Warnings**:
```
Warning: "Content is short (45 words, minimum 100)"
Warning: "Sections are very short on average"
Warning: "Content may contain repetitive text"
These warnings help identify quality issues but don't stop processing
```

**File Processing Errors**:
```
Error: "Research file not found: /path/to/file"
Solution: Scripts now validate file existence and provide full paths
Check that your input directories contain the expected files
```

**API Retry Logic**:
```
Info: "API request failed (attempt 1/3): rate limit exceeded"
Info: "Retrying in 2 seconds..."
The scripts now automatically retry failed requests with exponential backoff
```

**Progress Tracking**:
```
Info: "Processing domain 3/10: biochemistry"
Info: "Processing entity research 2/5: karl_friston"
All scripts now show clear progress indicators
```

## Quality Assurance

### Content Validation
After generation, validate outputs:

1. **Check file completeness**:
   ```bash
   find data/ -name "*.md" -exec wc -l {} + | sort -n
   ```

2. **Validate JSON structure**:
   ```bash
   find data/ -name "*.json" -exec python -m json.tool {} \; > /dev/null
   ```

3. **Review content quality**:
   - Open sample Markdown files
   - Check for coherent structure and content
   - Verify domain-specific terminology usage

### Metrics Analysis
Use the generated metrics to assess quality:

```python
import json

# Load curriculum metrics
with open('data/visualizations/metrics/curriculum_metrics.json', 'r') as f:
    metrics = json.load(f)

# Analyze curriculum characteristics
for curriculum in metrics:
    print(f"Entity: {curriculum['entity_name']}")
    print(f"  Sections: {curriculum['section_count']}")
    print(f"  Learning objectives: {curriculum['objectives_count']}")
    print(f"  Code examples: {curriculum['code_block_count']}")
    print(f"  Math expressions: {curriculum['math_expressions_count']}")
    print(f"  Words per section: {curriculum['words_per_section']:.1f}")
    print()
```

## Advanced Usage

### Batch Processing
Process multiple datasets efficiently:

```bash
#!/bin/bash
# batch_process.sh

# Set up environment
export PERPLEXITY_API_KEY="your-key"
export OPENROUTER_API_KEY="your-key"

# Process multiple domain sets
for domain_set in neuroscience machine_learning biology psychology; do
    echo "Processing domain set: $domain_set"
    
    # Switch to domain-specific input
    cp -r "inputs/${domain_set}" "data/domain_research/"
    
    # Run full pipeline
    uv run start-curriculum --non-interactive --stages domain-research
    uv run start-curriculum --non-interactive --stages entity-research
    uv run start-curriculum --non-interactive --stages curriculum
    uv run start-curriculum --non-interactive --stages visualizations
    uv run start-curriculum --non-interactive --stages translations
    
    # Archive results
    mv data "results/${domain_set}_$(date +%Y%m%d_%H%M%S)"
    mkdir -p data/{domain_research,audience_research,written_curriculums,visualizations,translated_curriculums}
done
```

### Custom Integration
Integrate with external systems:

```python
# custom_integration.py
import json
import subprocess
from pathlib import Path

def run_curriculum_pipeline(domain_files, entity_files, output_dir):
    """Run the full curriculum generation pipeline with custom inputs."""
    
    # Prepare input directories
    setup_inputs(domain_files, entity_files)
    
    # Run pipeline
    steps = [
        "1_Research_Domain.py",
        "1_Research_Entity.py", 
        "2_Write_Introduction.py",
        "3_Introduction_Visualizations.py",
        "4_Translate_Introductions.py"
    ]
    
    results = {}
    for step in steps:
        result = subprocess.run(
            ["python", step], 
            capture_output=True, 
            text=True,
            cwd="learning/curriculum_creation"
        )
        results[step] = {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
    
    # Collect outputs
    return collect_results(output_dir)

def setup_inputs(domain_files, entity_files):
    """Set up input files for processing."""
    input_dir = Path("data")
    
    # Copy domain files
    domain_dir = input_dir / "Domain"
    domain_dir.mkdir(parents=True, exist_ok=True)
    for domain_file in domain_files:
        shutil.copy(domain_file, domain_dir)
    
    # Copy entity files
    entity_dir = input_dir / "Entity"  
    entity_dir.mkdir(parents=True, exist_ok=True)
    for entity_file in entity_files:
        shutil.copy(entity_file, entity_dir)

def collect_results(output_dir):
    """Collect all generated results."""
    results = {
        "curricula": list(Path("data/written_curriculums").rglob("*.md")),
        "visualizations": list(Path("data/visualizations").rglob("*")),
        "translations": list(Path("data/translated_curriculums").rglob("*.md")),
        "metrics": "data/visualizations/metrics/curriculum_metrics.json"
    }
    
    # Copy to custom output directory if specified
    if output_dir:
        shutil.copytree("data", output_dir, dirs_exist_ok=True)
    
    return results
```

## Performance Optimization

### API Rate Limiting
The scripts include built-in rate limiting, but for heavy usage:

1. **Monitor API usage**:
   ```bash
   # Track API calls in logs
   grep -c "API call" *.log
   ```

2. **Batch processing delays**:
   ```python
   # Add delays between batches
   import time
   time.sleep(2)  # 2-second delay between API calls
   ```

3. **Parallel processing**:
   ```bash
   # Process multiple domains in parallel
   uv run start-curriculum --non-interactive --stages domain-research &
   uv run start-curriculum --non-interactive --stages entity-research &
   wait
   ```

### Resource Management
For large datasets:

1. **Memory optimization**:
   - Process files in batches
   - Clear intermediate variables
   - Use generators for large file lists

2. **Storage management**:
   ```bash
   # Compress old results
   tar -czf "results_$(date +%Y%m%d).tar.gz" data/
   rm -rf data/*
   ```

3. **Network optimization**:
   - Use CDN endpoints when available
   - Cache API responses locally
   - Implement retry mechanisms with exponential backoff

This completes the comprehensive usage guide for the Active Inference curriculum creation scripts.
