path = r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk\OneBuk\frontend\src\pages\LessonEnvironmentPage.jsx'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

old_active_q = """          const activeQ = dynamicQuestion ? {
            id: dynamicQuestion.id,
            question: dynamicQuestion.prompt,
            options: dynamicQuestion.options.map(o => ({
              text: o.text,
              isCorrect: !!o.is_correct,
              explanation: o.explanation
            }))
          } : practiceQuestion;"""

new_active_q = """          const activeQ = dynamicQuestion ? {
            id: dynamicQuestion.activity_id || dynamicQuestion.id || 'dynamic_q',
            question: dynamicQuestion.question || dynamicQuestion.prompt || 'Concept Challenge Question',
            options: (dynamicQuestion.options || []).map(o => ({
              text: o.text || '',
              isCorrect: !!o.is_correct || !!o.isCorrect,
              explanation: o.explanation || o.hint || (o.is_correct ? 'Correct! Well done.' : 'Review this concept to master the principle.')
            }))
          } : practiceQuestion;"""

assert old_active_q in content, "old_active_q not found"
content = content.replace(old_active_q, new_active_q, 1)

old_fetch_1 = """                        const res = await axios.get(`/api/quiz/next?topic_id=${encodeURIComponent(activeLesson.id)}&student_id=${studentId}`);
                        if (res.data?.question) {
                          setDynamicQuestion(res.data.question);
                        }"""

new_fetch_1 = """                        const topicParam = activeContext?.topicId || activeLesson.id;
                        const res = await axios.get(`/api/quiz/next?topic_id=${encodeURIComponent(topicParam)}&concept_id=${encodeURIComponent(targetConceptId)}&student_id=${studentId}`);
                        if (res.data?.question && res.data?.options) {
                          setDynamicQuestion(res.data);
                        }"""

assert old_fetch_1 in content, "old_fetch_1 not found"
content = content.replace(old_fetch_1, new_fetch_1, 1)

old_submit = """                      if (dynamicQuestion) {
                        try {
                          const res = await axios.post('/api/quiz/answer', {
                            student_id: studentId,
                            topic_id: activeLesson.id,
                            question_id: dynamicQuestion.id,
                            selected_option: selectedOpt.text,
                            is_correct: isCorrect,
                            response_time_seconds: duration
                          });
                          setAnswerFeedback(res.data);
                        } catch (err) {
                          console.warn('Quiz submit answer warning:', err);
                        }
                      }"""

new_submit = """                      if (dynamicQuestion) {
                        try {
                          const topicParam = activeContext?.topicId || activeLesson.id;
                          const res = await axios.post('/api/quiz/answer', {
                            student_id: studentId,
                            topic_id: topicParam,
                            activity_id: activeQ.id,
                            concept_id: targetConceptId,
                            selected_option: practiceAnswer,
                            is_correct: isCorrect,
                            time_spent_seconds: duration
                          });
                          setAnswerFeedback(res.data);
                        } catch (err) {
                          console.warn('Quiz submit answer warning:', err);
                        }
                      }"""

assert old_submit in content, "old_submit not found"
content = content.replace(old_submit, new_submit, 1)

old_fetch_2 = """                          const res = await axios.get(`/api/quiz/next?topic_id=${encodeURIComponent(activeLesson.id)}&student_id=${studentId}`);
                          if (res.data?.question) {
                            setDynamicQuestion(res.data.question);
                          }"""

new_fetch_2 = """                          const topicParam = activeContext?.topicId || activeLesson.id;
                          const res = await axios.get(`/api/quiz/next?topic_id=${encodeURIComponent(topicParam)}&concept_id=${encodeURIComponent(targetConceptId)}&student_id=${studentId}`);
                          if (res.data?.question && res.data?.options) {
                            setDynamicQuestion(res.data);
                          }"""

assert old_fetch_2 in content, "old_fetch_2 not found"
content = content.replace(old_fetch_2, new_fetch_2, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("SUCCESS: LessonEnvironmentPage.jsx quiz handling updated")
