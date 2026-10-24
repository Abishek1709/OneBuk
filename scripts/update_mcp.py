import re
import json

path = r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk\backend\core\memory_control_plane.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = '''    def recall(
        self,
        student_id: int,
        query: str = "",
        memory_types: Optional[List[str]] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Retrieves relevant memory items across allowed memory types.
        Combines recency, importance, and lexical keyword matching.
        """
        with self._get_connection() as conn:
            type_filter = ""
            params: List[Any] = [student_id]

            if memory_types:
                placeholders = ",".join("?" for _ in memory_types)
                type_filter = f" AND memory_type IN ({placeholders})"
                params.extend(memory_types)

            cursor = conn.execute(
                f"""
                SELECT memory_id, student_id, session_id, memory_type,
                       key_tag, content, metadata_json, created_at, importance, access_count
                FROM mcp_memory_store
                WHERE student_id = ? {type_filter}
                ORDER BY created_at DESC
                LIMIT ?
                """,
                params + [limit * 3]
            )
            rows = cursor.fetchall()

            if not rows:
                return []

            results = []
            tokens = [t.lower() for t in re.findall(r"\\w+", query) if len(t) > 2]

            for r in rows:
                content = r["content"]
                content_lower = content.lower()
                score = r["importance"]

                # Keyword match bonus
                if tokens:
                    matches = sum(1 for t in tokens if t in content_lower)
                    score += matches * 0.5

                results.append({
                    "memory_id": r["memory_id"],
                    "student_id": r["student_id"],
                    "session_id": r["session_id"],
                    "memory_type": r["memory_type"],
                    "key_tag": r["key_tag"],
                    "content": content,
                    "metadata": json.loads(r["metadata_json"] or "{}"),
                    "created_at": r["created_at"],
                    "score": round(score, 3)
                })

            results.sort(key=lambda x: x["score"], reverse=True)
            top_results = results[:limit]

            # Update access counts
            mem_ids = [m["memory_id"] for m in top_results]
            if mem_ids:
                ph = ",".join("?" for _ in mem_ids)
                conn.execute(f"UPDATE mcp_memory_store SET access_count = access_count + 1 WHERE memory_id IN ({ph})", mem_ids)
                conn.commit()

            return top_results'''

replacement = '''    def recall(
        self,
        student_id: int,
        query: str = "",
        memory_types: Optional[List[str]] = None,
        limit: int = 5,
        concept_id: Optional[str] = None,
        tag_filter: Optional[List[str]] = None,
        require_query_match: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Retrieves relevant memory items across allowed memory types.
        Combines recency, importance, lexical keyword matching, and domain scoping.
        """
        with self._get_connection() as conn:
            type_filter = ""
            params: List[Any] = [student_id]

            if memory_types:
                placeholders = ",".join("?" for _ in memory_types)
                type_filter = f" AND memory_type IN ({placeholders})"
                params.extend(memory_types)

            cursor = conn.execute(
                f"""
                SELECT memory_id, student_id, session_id, memory_type,
                       key_tag, content, metadata_json, created_at, importance, access_count
                FROM mcp_memory_store
                WHERE student_id = ? {type_filter}
                ORDER BY created_at DESC
                LIMIT ?
                """,
                params + [limit * 5]
            )
            rows = cursor.fetchall()

            if not rows:
                return []

            results = []
            tokens = [t.lower() for t in re.findall(r"\\w+", query) if len(t) > 2]

            for r in rows:
                key_tag = r["key_tag"] or ""
                # Domain tag scoping
                if tag_filter and key_tag not in tag_filter:
                    continue

                content = r["content"]
                content_lower = content.lower()
                score = r["importance"]

                # Keyword match bonus
                matches = 0
                if tokens:
                    matches = sum(1 for t in tokens if t in content_lower)
                    score += matches * 0.5
                    if require_query_match and matches == 0:
                        # Memory has zero relevance to current student query
                        continue

                results.append({
                    "memory_id": r["memory_id"],
                    "student_id": r["student_id"],
                    "session_id": r["session_id"],
                    "memory_type": r["memory_type"],
                    "key_tag": key_tag,
                    "content": content,
                    "metadata": json.loads(r["metadata_json"] or "{}"),
                    "created_at": r["created_at"],
                    "score": round(score, 3)
                })

            results.sort(key=lambda x: x["score"], reverse=True)
            top_results = results[:limit]

            # Update access counts
            mem_ids = [m["memory_id"] for m in top_results]
            if mem_ids:
                ph = ",".join("?" for _ in mem_ids)
                conn.execute(f"UPDATE mcp_memory_store SET access_count = access_count + 1 WHERE memory_id IN ({ph})", mem_ids)
                conn.commit()

            return top_results'''

target_lf = target.replace('\r\n', '\n')
content_lf = content.replace('\r\n', '\n')
replacement_lf = replacement.replace('\r\n', '\n')

assert target_lf in content_lf, "Target not found in content_lf!"
content_lf = content_lf.replace(target_lf, replacement_lf, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content_lf)

print("SUCCESS: memory_control_plane.py updated")
