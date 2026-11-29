package ru.mirea.recruitment;
import java.util.Set;
public record Vacancy(String title, Set<String> requiredSkills, int minExperience) {}
