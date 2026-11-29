package ru.mirea.recruitment;
import java.util.*;
public class Demo {
    public static void main(String[] args) {
        Vacancy v=new Vacancy("Python-разработчик",Set.of("Python","SQL","Git"),2);
        List<Candidate> people=List.of(new Candidate("Иван Петров",Set.of("Python","SQL","Git"),3),new Candidate("Анна Смирнова",Set.of("Python","Git"),1));
        new RecruitmentMatcher().rank(v,people).forEach(r -> System.out.printf(Locale.ROOT,"%.2f%% | %s%n",r.score(),r.candidate().name()));
    }
}
