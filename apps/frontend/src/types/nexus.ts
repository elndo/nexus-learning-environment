export type ContentStatus = 'draft' | 'in_review' | 'verified' | 'published' | 'deprecated';
export type DifficultyLevel = 'Beginner' | 'Intermediate' | 'Advanced';
export type RoleName = 'learner' | 'editor' | 'admin';

export interface LearningPath {
  slug: string;
  title: string;
  careerTrack: string;
  level: DifficultyLevel;
  estimatedHours: number;
  summary: string;
  outcome: string;
  courseSlugs: string[];
  progressPercent: number;
}

export interface Course {
  slug: string;
  title: string;
  domain: 'Network Engineering' | 'Linux & Infrastructure' | 'Cybersecurity';
  level: DifficultyLevel;
  estimatedHours: number;
  summary: string;
  moduleCount: number;
  lessonSlugs: string[];
  progressPercent: number;
  status: ContentStatus;
}

export interface GlossaryTerm {
  term: string;
  indonesia: string;
  definition: string;
}

export interface CommandExample {
  title: string;
  platform: string;
  command: string;
  explanation: string;
}

export interface KnowledgeCheckItem {
  id: string;
  prompt: string;
  options: { id: string; text: string; isCorrect: boolean; reason: string }[];
}

export interface Lesson {
  slug: string;
  courseSlug: string;
  title: string;
  summary: string;
  domain: string;
  level: DifficultyLevel;
  estimatedMinutes: number;
  prerequisites: string[];
  objectives: string[];
  sections: { id: string; heading: string; paragraphs: string[] }[];
  glossary: GlossaryTerm[];
  realWorldContext: string;
  diagramKind: 'osi-encapsulation' | 'isolated-lab' | 'vlan-trunk';
  commands: CommandExample[];
  expectedOutput: string;
  troubleshooting: { symptom: string; cause: string; diagnosis: string; fix: string }[];
  practicePrompt: string;
  knowledgeCheck: KnowledgeCheckItem[];
  references: { label: string; url: string }[];
  version: string;
  status: ContentStatus;
}

export interface LabItem {
  slug: string;
  labCode: string;
  title: string;
  domain: string;
  level: DifficultyLevel;
  estimatedMinutes: number;
  summary: string;
  prerequisites: string[];
  softwareRequirements: string[];
  trustBoundary: string;
  safetyNote: string;
  isIsolatedSecurityLab: boolean;
  ipTable: { device: string; role: string; iface: string; ip: string; notes: string }[];
  steps: { title: string; detail: string; command?: string; expected: string }[];
  troubleshooting: string[];
  resetSteps: string[];
  checklist: string[];
  rubric: { criterion: string; weightPercent: number; description: string }[];
  screenshotStatus: string;
  status: ContentStatus;
}

export interface ExamQuestion {
  id: string;
  objectiveCode: string;
  difficulty: DifficultyLevel;
  prompt: string;
  options: { id: string; label: string; text: string; isCorrect: boolean; distractorReason: string }[];
  explanationCorrect: string;
  reference: string;
}

export interface CareerTicket {
  id: string;
  code: string;
  roleTrack: 'NOC' | 'Network Engineer' | 'IT Infrastructure' | 'SOC';
  title: string;
  priority: 'P1 Critical' | 'P2 High' | 'P3 Medium';
  slaMinutes: number;
  summary: string;
  context: string;
  sampleLog: string;
  tasks: string[];
  rubric: string[];
}

export interface SkillMetric {
  id: string;
  domain: string;
  skill: string;
  targetRole: string;
  scorePercent: number;
  evidenceCount: number;
  gapNote: string;
}

export interface CertificationTrack {
  code: string;
  vendor: string;
  title: string;
  version: string;
  effectiveDate: string;
  verificationStatus: 'Verified' | 'Needs Verification';
  note: string;
  sourceUrl: string;
}

export interface SourceEntry {
  sourceId: string;
  category: string;
  publisher: string;
  title: string;
  url: string;
  version: string;
  license: string;
  status: string;
}

export interface AdminContentItem {
  id: string;
  title: string;
  type: 'Lesson' | 'Lab' | 'Question Bank' | 'Diagram';
  version: string;
  owner: string;
  status: ContentStatus;
  reviewDate: string;
  license: string;
}
