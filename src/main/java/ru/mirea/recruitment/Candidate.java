package ru.mirea.recruitment;
import java.util.Set;
public record Candidate(String name, Set<String> skills, int experienceYears) {}
