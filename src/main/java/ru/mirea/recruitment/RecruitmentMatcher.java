package ru.mirea.recruitment;
import java.util.*;
public final class RecruitmentMatcher {
    public double score(Vacancy vacancy, Candidate candidate) {
        Set<String> required = normalized(vacancy.requiredSkills());
        Set<String> actual = normalized(candidate.skills());
        long matched = required.stream().filter(actual::contains).count();
        double skillPart = required.isEmpty() ? 1.0 : (double) matched / required.size();
        double expPart = vacancy.minExperience() <= 0 ? 1.0 : Math.min(1.0, (double) candidate.experienceYears() / vacancy.minExperience());
        return Math.round((70 * skillPart + 30 * expPart) * 100.0) / 100.0;
    }
    public List<MatchResult> rank(Vacancy vacancy, List<Candidate> candidates) {
        return candidates.stream().map(c -> new MatchResult(c, score(vacancy,c)))
            .sorted(Comparator.comparingDouble(MatchResult::score).reversed().thenComparing(r -> r.candidate().name(), String.CASE_INSENSITIVE_ORDER)).toList();
    }
    private static Set<String> normalized(Set<String> values) { Set<String> out=new HashSet<>(); for(String v:values) out.add(v.trim().toLowerCase(Locale.ROOT)); return out; }
}
