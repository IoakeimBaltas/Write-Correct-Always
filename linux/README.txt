WRITE CORRECT ALWAYS για Linux (X11) - ελληνικά, αγγλικά, γαλλικά

ΕΓΚΑΤΑΣΤΑΣΗ: άνοιξε τερματικό στον φάκελο και γράψε   bash install.sh
ΑΦΑΙΡΕΣΗ:                                               bash uninstall.sh

Space              διορθώνει τη λέξη
Backspace μετά     αναιρεί τη διόρθωση (τη 2η φορά μαθαίνει τη λέξη)
Tab / βελάκια      βάζει / αλλάζει πρόταση
Esc                κρύβει τις προτάσεις
Ctrl+Alt+G         on/off

WAYLAND: δεν υποστηρίζεται (μόνο εφαρμογές X11 εκεί). Έλεγχος: echo $XDG_SESSION_TYPE
ΚΩΔΙΚΟΙ: στο Linux δεν αναγνωρίζονται τα πεδία κωδικών. Αν ο κωδικός σου έχει κενά, πάτα πρώτα Ctrl+Alt+G.
Γι' αυτό το Enter δεν διορθώνει. Αλλάζει στο settings.ini με enter = 1.
ΡΥΘΜΙΣΕΙΣ: ~/.config/write-correct-always/settings.ini (γαλλικά, προτάσεις, εξαιρέσεις όπως VS Code και τερματικά).
Οι λέξεις που δεν θέλεις να διορθώνονται: ~/.config/write-correct-always/my_words.txt, μία σε κάθε γραμμή.
Δεν συνδέεται στο ίντερνετ.
