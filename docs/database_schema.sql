-- SySA Project - PostgreSQL Database Schema
-- Version 1.0
-- Based on SySA_Gemini_Plan.md section 3.3

-- -- Optional Extensions (Consider enabling if needed)
-- CREATE EXTENSION IF NOT EXISTS pg_trgm; -- For trigram similarity/indexing
-- CREATE EXTENSION IF NOT EXISTS vector; -- For pgvector if storing vectors directly

-- Table to store information about target universities
CREATE TABLE universities (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    domain VARCHAR(255) NOT NULL UNIQUE, -- Primary domain for scraping
    crawl_config_json JSONB, -- Scraper-specific settings (e.g., start URLs, depth)
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE universities IS 'Stores information about the target universities being scraped.';
COMMENT ON COLUMN universities.crawl_config_json IS 'Stores scraper configuration specific to this university.';

-- Enum types for status fields to ensure consistency
CREATE TYPE processing_status AS ENUM ('PENDING', 'IN_PROGRESS', 'SUCCESS', 'FAILED');

-- Table to store metadata about each discovered syllabus
CREATE TABLE syllabi (
    id BIGSERIAL PRIMARY KEY,
    university_id INTEGER NOT NULL REFERENCES universities(id) ON DELETE CASCADE,
    source_url TEXT NOT NULL UNIQUE, -- The exact URL where the syllabus was found
    raw_file_path TEXT, -- Path/key in raw file storage (e.g., S3 key, local path)
    file_format VARCHAR(10), -- e.g., 'pdf', 'docx', 'html', 'txt'
    file_size_bytes BIGINT, -- Size of the raw file
    file_content_hash VARCHAR(64), -- SHA-256 hash of the raw file content to detect duplicates/changes
    download_timestamp TIMESTAMPTZ NOT NULL,
    last_seen_timestamp TIMESTAMPTZ, -- When the syllabus was last confirmed to exist at the source_url
    parser_status processing_status DEFAULT 'PENDING',
    parser_error_message TEXT, -- Details if parsing failed
    processor_status processing_status DEFAULT 'PENDING', -- Status for text cleaning/vectorization
    processor_error_message TEXT, -- Details if processing failed
    inferred_course_code VARCHAR(50),
    inferred_course_title VARCHAR(255),
    extracted_text_hash VARCHAR(64), -- SHA-256 hash of the *extracted* text content
    vector_representation_path TEXT, -- Path/key to the stored vector file, or NULL if stored differently
    contains_potential_pii BOOLEAN DEFAULT FALSE, -- Flag indicating if potential PII was detected
    -- Add other extracted metadata fields as needed, e.g.:
    -- inferred_instructor VARCHAR(255),
    -- inferred_term VARCHAR(50),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Add indexes for frequently queried columns
CREATE INDEX idx_syllabi_university_id ON syllabi(university_id);
CREATE INDEX idx_syllabi_parser_status ON syllabi(parser_status);
CREATE INDEX idx_syllabi_processor_status ON syllabi(processor_status);
CREATE INDEX idx_syllabi_file_content_hash ON syllabi(file_content_hash);
CREATE INDEX idx_syllabi_extracted_text_hash ON syllabi(extracted_text_hash);

-- Optional: Add trigram index if searching text fields often
-- CREATE INDEX idx_syllabi_source_url_trgm ON syllabi USING gin (source_url gin_trgm_ops);

COMMENT ON TABLE syllabi IS 'Stores metadata and processing status for each discovered syllabus.';
COMMENT ON COLUMN syllabi.source_url IS 'Unique URL where the syllabus file was discovered.';
COMMENT ON COLUMN syllabi.raw_file_path IS 'Identifier for the raw syllabus file in storage (e.g., S3 key).';
COMMENT ON COLUMN syllabi.file_content_hash IS 'SHA-256 hash of the original downloaded file content.';
COMMENT ON COLUMN syllabi.extracted_text_hash IS 'SHA-256 hash of the text extracted after parsing.';
COMMENT ON COLUMN syllabi.vector_representation_path IS 'Identifier for the vector representation in storage, if applicable.';
COMMENT ON COLUMN syllabi.contains_potential_pii IS 'Flag set if the parser/processor detects potential PII.';


-- Table to define the different similarity metrics used
CREATE TABLE similarity_metrics (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE, -- e.g., 'tfidf_cosine', 'doc2vec_cosine', 'sentencebert_cosine'
    description TEXT,
    parameters JSONB, -- Store parameters used for this metric (e.g., vector dimensions, model name)
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE similarity_metrics IS 'Defines the different similarity calculation methods available.';
COMMENT ON COLUMN similarity_metrics.parameters IS 'Stores configuration parameters specific to the metric calculation.';

-- Table to store the calculated similarity scores (Top N approach)
CREATE TABLE syllabus_similarity_topn (
    source_syllabus_id BIGINT NOT NULL REFERENCES syllabi(id) ON DELETE CASCADE,
    target_syllabus_id BIGINT NOT NULL REFERENCES syllabi(id) ON DELETE CASCADE,
    metric_id INTEGER NOT NULL REFERENCES similarity_metrics(id) ON DELETE CASCADE,
    rank INTEGER NOT NULL CHECK (rank > 0), -- Rank of similarity (1 = most similar)
    score DOUBLE PRECISION NOT NULL, -- The calculated similarity score
    calculated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (source_syllabus_id, metric_id, rank), -- Ensures rank is unique per source/metric
    CONSTRAINT check_different_syllabi CHECK (source_syllabus_id <> target_syllabus_id)
);

-- Add indexes for querying similarity results
CREATE INDEX idx_similarity_target_syllabus ON syllabus_similarity_topn(target_syllabus_id);
CREATE INDEX idx_similarity_metric ON syllabus_similarity_topn(metric_id);
CREATE INDEX idx_similarity_score ON syllabus_similarity_topn(score); -- Useful for score thresholds

COMMENT ON TABLE syllabus_similarity_topn IS 'Stores the top N most similar syllabi for each source syllabus, based on a specific metric.';
COMMENT ON COLUMN syllabus_similarity_topn.rank IS 'The rank of the target syllabus in similarity to the source (1 being the most similar).';
COMMENT ON COLUMN syllabus_similarity_topn.score IS 'The similarity score calculated by the specified metric.';


-- Optional: Table to store raw extracted text if not storing elsewhere
-- CREATE TABLE syllabus_extracted_text (
--     syllabus_id BIGINT PRIMARY KEY REFERENCES syllabi(id) ON DELETE CASCADE,
--     extracted_text TEXT NOT NULL,
--     extracted_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
-- );
-- COMMENT ON TABLE syllabus_extracted_text IS 'Stores the full raw text extracted from syllabus files (optional, could be in object storage).';


-- Function to automatically update 'updated_at' timestamps
CREATE OR REPLACE FUNCTION trigger_set_timestamp()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers to update 'updated_at' on relevant tables
CREATE TRIGGER set_timestamp_universities
BEFORE UPDATE ON universities
FOR EACH ROW
EXECUTE FUNCTION trigger_set_timestamp();

CREATE TRIGGER set_timestamp_syllabi
BEFORE UPDATE ON syllabi
FOR EACH ROW
EXECUTE FUNCTION trigger_set_timestamp();

-- Note: similarity_metrics and syllabus_similarity_topn might not need update triggers
-- if they are typically inserted and not updated, or if updates signify recalculations
-- where 'calculated_at' is more relevant. Add if needed.
