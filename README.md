# Parallel Graph Processing

## Autor

Aleksa Ćup SV27/2022

## Opis problema

Grafovi predstavljaju jedan od osnovnih modela za reprezentaciju realnih sistema, kao što su
računarske mreže, društvene mreže, saobraćajne mreže i razni sistemi međusobno povezanih entiteta.
Zbog velikog broja čvorova i ivica, obrada grafova može biti računski zahtevna, posebno kada se
izvodi sekvencijalno.

Cilj ovog projekta je analiza i poređenje sekvencijalnih i paralelnih implementacija osnovnih
algoritama za manipulaciju grafovima, sa posebnim fokusom na performanse i skaliranje programa.

U okviru projekta razmatraju se veliki grafovi, kako bi se jasno uočio efekat paralelizacije i
razlike u ponašanju algoritama prilikom sekvencijalnog i paralelnog izvršavanja.

---

## Problem koji se rešava

Za dati graf potrebno je implementirati sledeće operacije:

- obilazak grafa korišćenjem algoritma Breadth-First Search (BFS)
- obilazak grafa korišćenjem algoritma Depth-First Search (DFS)
- računanje broja povezanih komponenti u grafu korišćenjem BFS i DFS algoritama
- analiza performansi sekvencijalnih i paralelnih rešenja

Graf je predstavljen u obliku liste susedstva i može biti neusmeren.

---

## Metodologija rešavanja

Projekat je podeljen u dva glavna dela:

### 1. Implementacija u Pythonu

U programskom jeziku Python biće realizovano:

- sekvencijalna implementacija BFS algoritma
- sekvencijalna implementacija DFS algoritma
- paralelna implementacija BFS algoritma korišćenjem multiprocessing biblioteke
- paralelna implementacija DFS algoritma, uz razmatranje ograničenja koja proističu iz njegove
rekurzivne prirode
- sekvencijalno i paralelno određivanje broja povezanih komponenti korišćenjem BFS i DFS algoritama
- merenje vremena izvršavanja algoritama za različite veličine i gustine grafova

Rezultati izvršavanja će se čuvati u datotekama radi dalje analize.

---

### 2. Implementacija u Rust-u

U programskom jeziku Rust biće realizovano:

- sekvencijalna implementacija BFS algoritma
- sekvencijalna implementacija DFS algoritma
- paralelna implementacija BFS algoritma korišćenjem niti (std::thread)
- paralelna implementacija DFS algoritma (std::thread)
- paralelno procesiranje grafa podelom posla po čvorovima ili podgrafovima
- sinhronizacija pristupa zajedničkim resursima
- merenje vremena izvršavanja i poređenje sa Python implementacijom (i sekvenc. i paralelno)
- sekvencijalno i paralelno određivanje broja povezanih komponenti u Rust-u

Rust implementacija ima za cilj da pokaže prednosti upravljanja memorijom na niskom nivou i
efikasnijeg paralelizma.

---

## Eksperimenti i evaluacija

Biće sprovedeni eksperimenti jakog i slabog skaliranja kako bi se uporedile:

- sekvencijalne i paralelne verzije BFS algoritma
- sekvencijalne i paralelne verzije DFS algoritma
- performanse BFS i DFS algoritama u Python-u
- performanse BFS i DFS algoritama u Rust-u

Rezultati će omogućiti analizu:

- ostvarenog ubrzanja u odnosu na broj procesorskih jezgara
- skalabilnosti paralelnih implementacija
- razlika u mogućnostima paralelizacije između BFS i DFS algoritama

---

## Vizualizacija

Na osnovu dobijenih rezultata biće generisani grafički prikazi koji ilustruju:
- vreme izvršavanja algoritama
- ostvareno ubrzanje paralelnih implementacija
- poređenje BFS i DFS algoritama u sekvencijalnom i paralelnom režimu

Vizualizacija će biti realizovana korišćenjem programskog jezika Rust.

