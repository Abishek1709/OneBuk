import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';

import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import ProtectedRoute from './components/ProtectedRoute';
import WorkstationLayout from './features/workstation/WorkstationLayout';
import WorkstationHome from './features/workstation/WorkstationHome';
import { DesktopPetOverlay } from './features/desktop_pet/DesktopPetOverlay';
import { TopicProvider } from './context/TopicContext';

// Lazy-loaded OS workspaces & 23 learning modules for faster initial load on Raspberry Pi 4
const WorkstationLab = lazy(() => import('./features/workstation/WorkstationLab'));
const WorkstationProgress = lazy(() => import('./features/workstation/WorkstationProgress'));
const BrainMapPage = lazy(() => import('./pages/BrainMapPage'));
const LessonEnvironmentPage = lazy(() => import('./pages/LessonEnvironmentPage'));
const BookTopicListPage = lazy(() => import('./pages/BookTopicListPage'));
const PetLoungePage = lazy(() => import('./pages/PetLoungePage').then((m) => ({ default: m.PetLoungePage })));

// Legacy Pages & Features (Preserved)
const HomePage = lazy(() => import('./pages/HomePage'));
const DiagnosticPage = lazy(() => import('./pages/DiagnosticPage'));
const GraphPage = lazy(() => import('./pages/GraphPage'));
const LearningPage = lazy(() => import('./pages/LearningPage'));
const IngestPage = lazy(() => import('./pages/IngestPage'));
const AdminPage = lazy(() => import('./pages/AdminPage'));
const SimulationPage = lazy(() => import('./features/simulation_lab/SimulationPage'));
const PathPage = lazy(() => import('./pages/PathPage'));
const ArenaPage = lazy(() => import('./features/challenge_arena/ArenaPage'));
const BattleView = lazy(() => import('./features/challenge_arena/BattleView'));
const FeatureSplashPage = lazy(() => import('./pages/FeatureSplashPage'));

const ExamLobby = lazy(() => import('./features/f09_exam_prep/ExamLobby'));
const ExamSession = lazy(() => import('./features/f09_exam_prep/ExamSession'));
const ExamResults = lazy(() => import('./features/f09_exam_prep/ExamResults'));
const FormulaExplorer = lazy(() => import('./features/f17_formula_forge/FormulaExplorer'));
const FormulaDrill = lazy(() => import('./features/f17_formula_forge/FormulaDrill'));
const WritingDesk = lazy(() => import('./features/f04_writing_workshop/WritingDesk'));
const TimelineView = lazy(() => import('./features/f19_time_machine/TimelineView'));
const RescueList = lazy(() => import('./features/f19_time_machine/RescueList'));
const SparkCard = lazy(() => import('./features/f11_daily_spark/SparkCard'));
const StoryLibrary = lazy(() => import('./features/f08_story_mode/StoryLibrary'));
const StoryReader = lazy(() => import('./features/f08_story_mode/StoryReader'));
const GamePicker = lazy(() => import('./features/f16_game_library/GamePicker'));
const MatchGame = lazy(() => import('./features/f16_game_library/MatchGame'));
const SortGame = lazy(() => import('./features/f16_game_library/SortGame'));
const DebateArena = lazy(() => import('./features/f18_debate_club/DebateArena'));
const CuriosityPanel = lazy(() => import('./features/f20_curiosity_corner/CuriosityPanel'));

// Phase 7 OS Apps (All 23 Modules Complete)
const TalentStage = lazy(() => import('./features/f06_talent_stage/TalentStage'));
const VoiceMode = lazy(() => import('./features/f10_voice_mode/VoiceMode'));
const ParentView = lazy(() => import('./features/f12_parent_window/ParentView'));
const PeerTutor = lazy(() => import('./features/f13_peer_tutor/PeerTutor'));
const TranslatorApp = lazy(() => import('./features/f14_multilingual/TranslatorApp'));
const UpdateEngine = lazy(() => import('./features/f21_update_engine/UpdateEngine'));
const MindfulPause = lazy(() => import('./features/f22_mindful_pause/MindfulPause'));
const ClassRadio = lazy(() => import('./features/f23_class_radio/ClassRadio'));
const VillageHubPage = lazy(() => import('./pages/VillageHubPage'));

function RouteLoader() {
  return (
    <div style={{
      minHeight: '50vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      color: '#5C626B',
      fontSize: '13px',
      fontFamily: 'system-ui, -apple-system, sans-serif'
    }}>
      Loading module...
    </div>
  );
}

function App() {
  return (
    <Router>
      <TopicProvider>
        <div className="app-container">
          <DesktopPetOverlay />
          <Suspense fallback={<RouteLoader />}>
            <Routes>
              {/* Public Authentication Routes */}
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              {/* Protected Routes inside Production Learner Workstation */}
              <Route element={<ProtectedRoute />}>
                <Route element={<WorkstationLayout />}>
                  {/* Primary Workstation Destinations */}
                  <Route path="/" element={<WorkstationHome />} />
                  <Route path="/books" element={<WorkstationHome />} />
                  <Route path="/book/:bookId" element={<BookTopicListPage />} />
                  <Route path="/apps" element={<HomePage />} />
                  <Route path="/os" element={<HomePage />} />
                  <Route path="/lesson/:bookId/:lessonId" element={<LessonEnvironmentPage />} />
                  <Route path="/lesson" element={<LessonEnvironmentPage />} />
                  <Route path="/learn/:conceptId" element={<LessonEnvironmentPage />} />
                  <Route path="/learn" element={<LessonEnvironmentPage />} />
                  <Route path="/simulate/:conceptId" element={<WorkstationLab />} />
                  <Route path="/lab/:conceptId" element={<WorkstationLab />} />
                  <Route path="/graph" element={<WorkstationProgress />} />
                  <Route path="/progress" element={<WorkstationProgress />} />
                  <Route path="/brainmap" element={<BrainMapPage />} />
                  <Route path="/brain-map" element={<BrainMapPage />} />
                  <Route path="/brain" element={<BrainMapPage />} />
                  <Route path="/pet" element={<PetLoungePage />} />
                  <Route path="/companion" element={<PetLoungePage />} />

                  {/* All 23 OneBuk OS Module Routes */}
                  <Route path="/diagnostic" element={<DiagnosticPage />} />
                  <Route path="/admin" element={<AdminPage />} />
                  <Route path="/ingest" element={<IngestPage />} />
                  <Route path="/path" element={<PathPage />} />
                  <Route path="/arena" element={<ArenaPage />} />
                  <Route path="/arena/battle/:conceptId" element={<BattleView />} />
                  <Route path="/app/:appId" element={<FeatureSplashPage />} />
                  <Route path="/prep" element={<ExamLobby />} />
                  <Route path="/exam" element={<ExamLobby />} />
                  <Route path="/exam/session/:paperId" element={<ExamSession />} />
                  <Route path="/exam/results/:attemptId" element={<ExamResults />} />
                  <Route path="/formula" element={<FormulaExplorer />} />
                  <Route path="/formulas" element={<FormulaExplorer />} />
                  <Route path="/formulas/drill" element={<FormulaDrill />} />
                  <Route path="/writing" element={<WritingDesk />} />
                  <Route path="/writing/:conceptId" element={<WritingDesk />} />
                  <Route path="/timeline" element={<TimelineView />} />
                  <Route path="/timemachine" element={<TimelineView />} />
                  <Route path="/timemachine/rescue" element={<RescueList />} />
                  <Route path="/spark" element={<SparkCard />} />
                  <Route path="/story" element={<StoryLibrary />} />
                  <Route path="/story/read/:conceptId" element={<StoryReader />} />
                  <Route path="/games" element={<GamePicker />} />
                  <Route path="/games/match" element={<MatchGame />} />
                  <Route path="/games/sort" element={<SortGame />} />
                  <Route path="/debate" element={<DebateArena />} />
                  <Route path="/debate/:conceptId" element={<DebateArena />} />
                  <Route path="/curiosity" element={<CuriosityPanel />} />
                  <Route path="/curiosity/:conceptId" element={<CuriosityPanel />} />

                  {/* 8 Newly Built OS Apps */}
                  <Route path="/stage" element={<TalentStage />} />
                  <Route path="/voice" element={<VoiceMode />} />
                  <Route path="/parent" element={<ParentView />} />
                  <Route path="/peer-tutor" element={<PeerTutor />} />
                  <Route path="/translate" element={<TranslatorApp />} />
                  <Route path="/system" element={<UpdateEngine />} />
                  <Route path="/pause" element={<MindfulPause />} />
                  <Route path="/radio" element={<ClassRadio />} />
                  <Route path="/village" element={<VillageHubPage />} />

                  {/* Legacy Page Fallbacks */}
                  <Route path="/legacy/home" element={<HomePage />} />
                  <Route path="/legacy/learn/:conceptId" element={<LearningPage />} />
                  <Route path="/legacy/simulate/:conceptId" element={<SimulationPage />} />
                  <Route path="/legacy/graph" element={<GraphPage />} />
                </Route>
              </Route>

              {/* Fallback Redirect */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </div>
      </TopicProvider>
    </Router>
  );
}

export default App;
