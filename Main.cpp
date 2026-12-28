// FIFTEEN PUZZLE PRO 6.0 — C++ / Win32 API
// MinGW:  g++ -std=c++17 fifteen_puzzle.cpp -o puzzle.exe -municode -mwindows -lgdi32 -lwinmm -static
#ifndef UNICODE
#define UNICODE
#define _UNICODE
#endif
#define NOMINMAX
#include <windows.h>
#include <windowsx.h>
#include <mmsystem.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <functional>
#include <map>
#include <random>
#include <string>
#include <vector>
#ifdef _MSC_VER
#pragma comment(lib, "gdi32.lib")
#pragma comment(lib, "user32.lib")
#pragma comment(lib, "winmm.lib")
#endif

using std::wstring;
constexpr UINT WM_VICTORY = WM_APP + 1;

// ---------- палитра ----------
const COLORREF BG = RGB(8, 13, 25), PANEL = RGB(17, 28, 48), PANEL2 = RGB(25, 39, 64),
PANEL3 = RGB(32, 50, 79), HOVER = RGB(43, 66, 101), TILE = RGB(38, 61, 96),
EDGE = RGB(85, 115, 158), ACCENT = RGB(134, 103, 255), ACCENT_HOVER = RGB(161, 138, 255),
CYAN = RGB(57, 215, 239), TEXTC = RGB(242, 245, 255), MUTED = RGB(145, 162, 194),
GOLD = RGB(255, 208, 120), LINEC = RGB(41, 60, 93);

// ---------- звук: WAV-файлы создаются в памяти ----------
class SoundBank {
    std::map<std::string, std::vector<uint8_t>> sounds;

    void tone(const std::string& name, const std::vector<double>& freqs,
        double duration, double volume, bool triangle = false) {
        const int rate = 22050, count = int(rate * duration);
        const double PI = 3.14159265358979;
        std::vector<uint8_t> w;
        auto text = [&](const char* s) { w.insert(w.end(), s, s + 4); };
        auto num = [&](uint32_t v, int bytes) {
            for (int i = 0; i < bytes; ++i) w.push_back(uint8_t(v >> (8 * i)));
            };
        text("RIFF"); num(36 + count * 2, 4); text("WAVE");
        text("fmt "); num(16, 4); num(1, 2); num(1, 2); num(rate, 4);
        num(rate * 2, 4); num(2, 2); num(16, 2);
        text("data"); num(count * 2, 4);
        for (int i = 0; i < count; ++i) {
            double t = double(i) / rate;
            double attack = std::min(1.0, i / (rate * 0.009));
            double release = 1.0 - double(i) / count;
            double s = 0;
            for (double f : freqs) {
                double v = std::sin(2 * PI * f * t);
                if (triangle) v = (2 / PI) * std::asin(v);
                s += v / freqs.size();
            }
            num(uint16_t(int16_t(s * attack * release * volume * 32767)), 2);
        }
        sounds[name] = std::move(w);
    }

public:
    bool enabled = true;

    SoundBank() {
        for (int n = 1; n < 26; ++n)
            tone("tile" + std::to_string(n), { 250.0 + n * 17 }, .045, .13, n % 2 != 0);
        tone("new", { 440, 554, 659 }, .18, .19);
        tone("undo", { 520, 390 }, .12, .17, true);
        tone("hint", { 660, 880, 1175 }, .2, .18);
        tone("difficulty", { 330, 494 }, .12, .17);
        tone("menu", { 580 }, .055, .12, true);
        tone("pause", { 440, 330 }, .12, .17);
        tone("victory", { 523, 659, 784, 988, 1175 }, .65, .2);
        tone("toggle", { 740, 980 }, .08, .15);
    }
    ~SoundBank() { PlaySoundW(nullptr, nullptr, 0); }

    void play(const std::string& name) {
        auto it = sounds.find(name);
        if (enabled && it != sounds.end())
            PlaySoundW(reinterpret_cast<LPCWSTR>(it->second.data()), nullptr,
                SND_MEMORY | SND_ASYNC | SND_NODEFAULT);
    }
};

// ---------- игровая логика ----------
class Puzzle {
public:
    struct State { std::vector<int> board, path; int moves, hints; };
    int size = 4, moves = 0, hints = 3;
    std::vector<int> board, path;   // path — плитки, ведущие к решению
    std::vector<State> history;
    std::mt19937 rng{ std::random_device{}() };

    std::vector<int> solved() const {
        std::vector<int> b(size * size, 0);
        for (int i = 0; i < size * size - 1; ++i) b[i] = i + 1;
        return b;
    }
    bool isSolved() const { return board == solved(); }
    int blank() const { return indexOf(0); }
    int indexOf(int v) const {
        return int(std::find(board.begin(), board.end(), v) - board.begin());
    }
    std::vector<int> neighbors(int i) const {
        std::vector<int> r;
        int row = i / size, col = i % size;
        if (row > 0) r.push_back(i - size);
        if (row < size - 1) r.push_back(i + size);
        if (col > 0) r.push_back(i - 1);
        if (col < size - 1) r.push_back(i + 1);
        return r;
    }
    void reset() {
        do {
            board = solved();
            path.clear();
            int previous = -1;
            for (int k = 0; k < std::max(45, size * size * 14); ++k) {
                int b = blank();
                auto opt = neighbors(b);
                if (opt.size() > 1)
                    opt.erase(std::remove(opt.begin(), opt.end(), previous), opt.end());
                int next = opt[rng() % opt.size()];
                path.push_back(board[next]);
                std::swap(board[b], board[next]);
                previous = b;
            }
        } while (isSolved());
        std::reverse(path.begin(), path.end());
        history.clear();
        moves = 0;
        hints = 3;
    }
    bool move(int i) {
        int b = blank();
        auto n = neighbors(b);
        if (std::find(n.begin(), n.end(), i) == n.end()) return false;
        history.push_back({ board, path, moves, hints });
        if (history.size() > 300) history.erase(history.begin());
        int tile = board[i];
        std::swap(board[b], board[i]);
        ++moves;
        if (!path.empty() && path.front() == tile) path.erase(path.begin());
        else path.insert(path.begin(), tile);
        return true;
    }
    bool undo() {
        if (history.empty()) return false;
        State s = history.back();
        history.pop_back();
        board = s.board; path = s.path; moves = s.moves; hints = s.hints;
        return true;
    }
};

// ---------- окно и интерфейс ----------
class App {
    enum Page { GAME, STATS, RULES, ABOUT };
    struct Button { RECT rc; std::function<void()> action; };
    struct Record { bool has = false; int moves = 0, seconds = 0; };
    struct Particle { double x, y, vx, vy; COLORREF color; int r; };

    HWND hwnd = nullptr;
    HDC dc = nullptr;
    Puzzle game;
    SoundBank sound;
    std::vector<Button> buttons;
    std::vector<Particle> particles;
    std::map<int, Record> best;
    Page page = GAME;
    wstring status = L"Готов к игре";
    POINT mouse{ -1, -1 };
    ULONGLONG startedAt = 0, accumulated = 0, hintUntil = 0, animStart = 0;
    bool paused = false, won = false, animating = false;
    int wins = 0, started = 0, hintTile = 0, animTile = 0, animFrom = 0, animTo = 0;
    int confettiFrames = 0;
    double boardX = 0, boardY = 0, cell = 1;

    // --- вспомогательное рисование ---
    void box(int x, int y, int w, int h, COLORREF fill, COLORREF border) {
        SelectObject(dc, GetStockObject(DC_BRUSH));
        SelectObject(dc, GetStockObject(DC_PEN));
        SetDCBrushColor(dc, fill);
        SetDCPenColor(dc, border);
        Rectangle(dc, x, y, x + w, y + h);
    }
    void box(int x, int y, int w, int h, COLORREF fill) { box(x, y, w, h, fill, fill); }
    void text(const wstring& s, int x, int y, int w, int h, int px, COLORREF color,
        bool bold = false, UINT flags = DT_LEFT | DT_SINGLELINE | DT_VCENTER) {
        HFONT f = CreateFontW(-px, 0, 0, 0, bold ? FW_BOLD : FW_NORMAL, 0, 0, 0,
            DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");
        HGDIOBJ old = SelectObject(dc, f);
        SetTextColor(dc, color);
        RECT rc{ x, y, x + w, y + h };
        DrawTextW(dc, s.c_str(), -1, &rc, flags | DT_NOPREFIX);
        SelectObject(dc, old);
        DeleteObject(f);
    }
    void button(const wstring& s, int x, int y, int w, int h, bool primary,
        std::function<void()> action) {
        RECT rc{ x, y, x + w, y + h };
        bool hover = PtInRect(&rc, mouse) != 0;
        box(x, y, w, h, primary ? (hover ? ACCENT_HOVER : ACCENT) : (hover ? HOVER : PANEL3));
        text(s, x, y, w, h, 13, TEXTC, true, DT_CENTER | DT_SINGLELINE | DT_VCENTER);
        buttons.push_back({ rc, action });
    }

    // --- действия ---
    void redraw() { InvalidateRect(hwnd, nullptr, FALSE); }
    int elapsed() const {
        ULONGLONG ms = accumulated;
        if (!paused && !won) ms += GetTickCount64() - startedAt;
        return int(ms / 1000);
    }
    static wstring timeText(int s) {
        wchar_t buf[32];
        wsprintfW(buf, L"%02d:%02d", s / 60, s % 60);
        return buf;
    }
    void showPage(Page p) {
        if (p == page) return;
        page = p;
        sound.play("menu");
    }
    void newGame(bool announce = true) {
        game.reset();
        startedAt = GetTickCount64();
        accumulated = hintUntil = 0;
        paused = won = animating = false;
        particles.clear();
        confettiFrames = 0;
        ++started;
        if (announce) { sound.play("new"); status = L"Новая игра началась"; }
    }
    void changeSize(int n) {
        if (n == game.size) return;
        game.size = n;
        newGame(false);
        sound.play("difficulty");
        status = L"Сложность изменена: " + std::to_wstring(n) + L" × " + std::to_wstring(n);
    }
    void moveTile(int i) {
        if (won || paused || animating) return;
        int to = game.blank();
        if (!game.move(i)) return;
        animTile = game.board[to];
        animFrom = i; animTo = to;
        animStart = GetTickCount64();
        animating = true;
        hintUntil = 0;
        sound.play("tile" + std::to_string(std::min(animTile, 25)));
    }
    void undo() {
        if (won || paused || animating || !game.undo()) return;
        hintUntil = 0;
        sound.play("undo");
        status = L"Последний ход отменён";
    }
    void hint() {
        if (won || paused || animating) return;
        if (game.hints <= 0) { status = L"Подсказки закончились"; return; }
        if (game.path.empty()) { status = L"Подсказка недоступна"; return; }
        int tile = game.path.front();
        auto n = game.neighbors(game.blank());
        if (std::find(n.begin(), n.end(), game.indexOf(tile)) == n.end()) {
            status = L"Подсказка недоступна";
            return;
        }
        --game.hints;
        hintTile = tile;
        hintUntil = GetTickCount64() + 1300;
        sound.play("hint");
        status = L"Подсказка: передвинь плитку " + std::to_wstring(tile);
    }
    void togglePause() {
        if (won || animating) return;
        if (!paused) accumulated += GetTickCount64() - startedAt;
        else startedAt = GetTickCount64();
        paused = !paused;
        sound.play("pause");
        status = paused ? L"Игра на паузе" : L"Игра продолжается";
    }
    void win() {
        accumulated += GetTickCount64() - startedAt;
        won = true;
        ++wins;
        int s = elapsed();
        Record& r = best[game.size];
        if (!r.has || game.moves < r.moves || (game.moves == r.moves && s < r.seconds))
            r = { true, game.moves, s };
        sound.play("victory");
        status = L"Победа! Отличная работа!";
        RECT rc;
        GetClientRect(hwnd, &rc);
        const COLORREF colors[] = { ACCENT, CYAN, GOLD, RGB(76,219,173), RGB(255,119,153) };
        particles.clear();
        for (int i = 0; i < 95; ++i)
            particles.push_back({ double(game.rng() % std::max(1L, rc.right)),
                -double(game.rng() % 300), int(game.rng() % 55) / 10.0 - 2.7,
                2 + int(game.rng() % 40) / 10.0, colors[game.rng() % 5],
                2 + int(game.rng() % 3) });
        confettiFrames = 90;
        PostMessageW(hwnd, WM_VICTORY, 0, 0);
    }

    // --- страницы ---
    void drawTile(int value, int x, int y, int side, bool highlight) {
        box(x + 2, y + 5, side, side, RGB(5, 10, 19));
        box(x, y, side, side, highlight ? ACCENT : TILE,
            highlight ? RGB(208, 198, 255) : EDGE);
        box(x + 7, y + 3, side - 14, 2, RGB(140, 162, 197));
        text(std::to_wstring(value), x, y, side, side,
            std::max(16, std::min(42, int(cell * .38))), TEXTC, true,
            DT_CENTER | DT_SINGLELINE | DT_VCENTER);
    }
    void drawBoard(int x, int y, int w, int h) {
        double side = std::max(100, std::min(w, h) - 30);
        cell = side / game.size;
        boardX = x + (w - side) / 2;
        boardY = y + (h - side) / 2;
        int bx = int(boardX), by = int(boardY), s = int(side);
        box(bx - 5, by - 5, s + 10, s + 10, RGB(20, 34, 58), RGB(66, 90, 126));
        box(bx, by, s, s, RGB(10, 20, 37));
        if (paused) {
            text(L"ПАУЗА", bx, by, s, s, 34, TEXTC, true,
                DT_CENTER | DT_SINGLELINE | DT_VCENTER);
            return;
        }
        bool showHint = GetTickCount64() < hintUntil;
        int tileSide = int(cell) - 8;
        for (int i = 0; i < game.size * game.size; ++i) {
            int tx = int(boardX + (i % game.size) * cell) + 4;
            int ty = int(boardY + (i / game.size) * cell) + 4;
            int v = game.board[i];
            if (v == 0) box(tx, ty, tileSide, tileSide, RGB(8, 15, 29), RGB(29, 45, 73));
            else if (!(animating && i == animTo))
                drawTile(v, tx, ty, tileSide, showHint && v == hintTile);
        }
        if (animating) {
            double t = std::min(1.0, (GetTickCount64() - animStart) / 150.0);
            double e = t * t * (3 - 2 * t);
            int n = game.size;
            double col = animFrom % n + (animTo % n - animFrom % n) * e;
            double row = animFrom / n + (animTo / n - animFrom / n) * e;
            drawTile(animTile, int(boardX + col * cell) + 4,
                int(boardY + row * cell) + 4, tileSide, false);
        }
        if (won) {
            box(bx, by + s / 2 - 40, s, 80, RGB(16, 26, 44), GOLD);
            text(L"ПОБЕДА!", bx, by + s / 2 - 40, s, 80, 36, GOLD, true,
                DT_CENTER | DT_SINGLELINE | DT_VCENTER);
        }
    }
    void metric(const wstring& title, const wstring& value, int x, int y, int w) {
        box(x, y, w, 62, PANEL2);
        text(title, x + 9, y + 6, w - 12, 18, 11, MUTED, true);
        text(value, x + 9, y + 27, w - 12, 28, 21, TEXTC, true);
    }
    void gamePage(int W, int H) {
        int rw = (W - 75) * 2 / 5, lw = W - 75 - rw, rx = 50 + lw;
        text(L"Игровое поле", 25, 85, lw, 30, 24, TEXTC, true);
        text(L"Собери числа по порядку и установи новый рекорд", 25, 116, lw, 20, 13, MUTED);
        box(25, 144, lw, H - 260, PANEL, LINEC);
        drawBoard(35, 154, lw - 20, H - 280);

        int cy = H - 104, bw = (lw - 30) / 4;
        box(25, cy, lw, 54, PANEL, LINEC);
        button(L"ОТМЕНА", 34, cy + 9, bw, 36, false, [this] { undo(); });
        button(L"ПОДСКАЗКА", 38 + bw, cy + 9, bw, 36, true, [this] { hint(); });
        button(L"ПАУЗА", 42 + 2 * bw, cy + 9, bw, 36, false, [this] { togglePause(); });
        button(L"НОВАЯ", 46 + 3 * bw, cy + 9, bw, 36, false, [this] { newGame(); });

        box(rx, 85, rw, 90, PANEL, LINEC);
        text(L"СЛОЖНОСТЬ", rx + 18, 95, rw, 20, 11, MUTED, true);
        int dw = (rw - 52) / 3;
        for (int n = 3; n <= 5; ++n)
            button(std::to_wstring(n) + L" × " + std::to_wstring(n),
                rx + 18 + (n - 3) * (dw + 8), 124, dw, 36, n == game.size,
                [this, n] { changeSize(n); });

        box(rx, 187, rw, 185, PANEL, LINEC);
        text(L"ТВОЙ ПРОГРЕСС", rx + 18, 196, rw, 20, 11, MUTED, true);
        int mw = (rw - 52) / 3;
        const Record& r = best[game.size];
        metric(L"ХОДЫ", std::to_wstring(game.moves), rx + 18, 224, mw);
        metric(L"ВРЕМЯ", timeText(elapsed()), rx + 26 + mw, 224, mw);
        metric(L"РЕКОРД", r.has ? std::to_wstring(r.moves) : L"—", rx + 34 + 2 * mw, 224, mw);
        text(L"Подсказки: " + std::to_wstring(game.hints) + L" из 3",
            rx + 18, 303, rw - 30, 22, 13, GOLD, true);
        text(game.moves ? L"Отлично! Продолжай." : L"Каждый ход приближает к победе",
            rx + 18, 332, rw - 30, 22, 12, MUTED);

        box(rx, 384, rw, H - 434, PANEL, LINEC);
        text(L"БЫСТРЫЕ КОМАНДЫ", rx + 18, 396, rw, 20, 11, MUTED, true);
        const wchar_t* keys[][2] = { { L"← ↑ → ↓", L"Перемещение плиток" },
            { L"Ctrl + Z", L"Отменить ход" },{ L"H", L"Использовать подсказку" },
            { L"Space", L"Пауза / продолжить" } };
        for (int i = 0; i < 4; ++i) {
            text(keys[i][0], rx + 18, 428 + i * 30, 90, 24, 13, CYAN, true);
            text(keys[i][1], rx + 115, 428 + i * 30, rw - 125, 24, 12, TEXTC);
        }
    }
    void statsPage(int W) {
        text(L"Статистика", 53, 108, 500, 36, 30, TEXTC, true);
        text(L"Результаты текущего запуска игры", 53, 148, 500, 22, 13, MUTED);
        int w = (W - 126) / 3;
        const wchar_t* titles[] = { L"ПОБЕДЫ", L"НАЧАТО ИГР", L"ТЕКУЩАЯ СЛОЖНОСТЬ" };
        const wstring values[] = { std::to_wstring(wins), std::to_wstring(started),
            std::to_wstring(game.size) + L" × " + std::to_wstring(game.size) };
        for (int i = 0; i < 3; ++i) metric(titles[i], values[i], 53 + i * (w + 10), 190, w);
        text(L"ЛИЧНЫЕ РЕКОРДЫ", 53, 280, 300, 22, 12, MUTED, true);
        for (int n = 3; n <= 5; ++n) {
            int y = 312 + (n - 3) * 52;
            box(53, y, W - 106, 44, PANEL2);
            text(std::to_wstring(n) + L" × " + std::to_wstring(n), 68, y, 100, 44, 15, TEXTC, true);
            const Record& r = best[n];
            wstring s = r.has ? std::to_wstring(r.moves) + L" ходов  •  " + timeText(r.seconds)
                : L"Пока нет результата";
            text(s, 180, y, W - 248, 44, 13, MUTED, false, DT_RIGHT | DT_SINGLELINE | DT_VCENTER);
        }
    }
    void rulesPage(int W) {
        text(L"Как играть", 53, 108, 500, 36, 30, TEXTC, true);
        text(L"Расположи плитки по возрастанию, оставив пустую клетку в конце.",
            53, 148, W - 106, 22, 13, MUTED);
        const wchar_t* rules[][2] = {
            { L"Перемещай плитки", L"Нажимай на соседнюю с пустой клеткой плитку или используй стрелки." },
            { L"Собери порядок", L"В первой клетке должна быть 1, затем 2, 3 и так далее." },
            { L"Используй подсказки", L"В каждой игре доступно три подсказки следующего правильного хода." },
            { L"Следи за временем", L"Старайся решить головоломку за меньшее число ходов и времени." },
            { L"Пауза и отмена", L"Приостанови таймер или отмени последний ход, если ошибся." } };
        for (int i = 0; i < 5; ++i) {
            int y = 188 + i * 72;
            box(53, y, W - 106, 62, PANEL2);
            text(L"0" + std::to_wstring(i + 1), 68, y + 8, 40, 24, 16, CYAN, true);
            text(rules[i][0], 118, y + 8, W - 190, 24, 14, TEXTC, true);
            text(rules[i][1], 118, y + 33, W - 190, 22, 13, MUTED);
        }
    }
    void aboutPage(int W) {
        text(L"О проекте", 53, 108, 500, 36, 30, TEXTC, true);
        text(L"FIFTEEN PUZZLE PRO 6.0", 53, 160, 500, 24, 16, CYAN, true);
        text(L"Классическая логическая игра «Пятнашки», разработанная на C++ с использованием Win32 API.",
            53, 190, W - 106, 22, 13, MUTED);
        box(53, 228, W - 106, 1, LINEC);
        text(L"АВТОР ПРОЕКТА", 53, 244, 300, 20, 11, MUTED, true);
        text(L"Сутемгенов Арнур Бекнурович", 53, 270, W - 106, 30, 23, TEXTC, true);
        text(L"Группа: ВТиПОр-252     •     Курс: 2", 53, 305, W - 106, 22, 13, CYAN, true);
        box(53, 345, W - 106, 1, LINEC);
        text(L"ВОЗМОЖНОСТИ", 53, 362, 300, 20, 11, MUTED, true);
        const wchar_t* items[] = { L"Три уровня сложности: 3×3, 4×4 и 5×5",
            L"Плавное перемещение плиток и подсветка подсказки",
            L"Три подсказки на каждую игру и отмена ходов",
            L"Пауза, таймер, рекорды и статистика",
            L"Уникальные звуковые эффекты и анимация победы" };
        for (int i = 0; i < 5; ++i)
            text(wstring(L"• ") + items[i], 53, 392 + i * 28, W - 106, 24, 13, TEXTC);
    }
    void render(int W, int H) {
        buttons.clear();
        box(0, 0, W, H, BG);
        text(L"FIFTEEN PUZZLE", 25, 14, 260, 30, 24, TEXTC, true);
        text(L"PRO 6.0  •  THINK. SLIDE. MASTER.", 25, 46, 260, 18, 11, MUTED, true);
        const wchar_t* names[] = { L"ИГРА", L"РЕЗУЛЬТАТЫ", L"ПРАВИЛА", L"О ПРОЕКТЕ" };
        const int widths[] = { 70, 112, 92, 108 };
        int x = W - 25 - 130 - 405;
        for (int i = 0; i < 4; ++i) {
            button(names[i], x, 22, widths[i], 34, page == i,
                [this, i] { showPage(Page(i)); });
            x += widths[i] + 6;
        }
        button(sound.enabled ? L"ЗВУК ВКЛ" : L"ЗВУК ВЫКЛ", W - 145, 22, 120, 34,
            sound.enabled, [this] { sound.enabled = !sound.enabled; sound.play("toggle"); });

        if (page == GAME) gamePage(W, H);
        else {
            box(25, 85, W - 50, H - 135, PANEL, LINEC);
            if (page == STATS) statsPage(W);
            else if (page == RULES) rulesPage(W);
            else aboutPage(W);
            button(L"← НАЗАД К ИГРЕ", 53, H - 108, 180, 40, true, [this] { showPage(GAME); });
        }
        box(25, H - 40, W - 50, 1, LINEC);
        text(L"FIFTEEN PUZZLE PRO 6.0", 25, H - 32, 300, 22, 11, MUTED, true);
        text(status, W - 525, H - 32, 500, 22, 11, MUTED, false,
            DT_RIGHT | DT_SINGLELINE | DT_VCENTER);

        if (page == GAME && confettiFrames > 0)
            for (const auto& p : particles)
                box(int(p.x), int(p.y), p.r * 2, p.r * 2, p.color);
    }
    void paint() {   // двойная буферизация, чтобы не мерцало
        PAINTSTRUCT ps;
        HDC screen = BeginPaint(hwnd, &ps);
        RECT rc;
        GetClientRect(hwnd, &rc);
        dc = CreateCompatibleDC(screen);
        HBITMAP bmp = CreateCompatibleBitmap(screen, rc.right, rc.bottom);
        HGDIOBJ old = SelectObject(dc, bmp);
        SetBkMode(dc, TRANSPARENT);
        render(rc.right, rc.bottom);
        BitBlt(screen, 0, 0, rc.right, rc.bottom, dc, 0, 0, SRCCOPY);
        SelectObject(dc, old);
        DeleteObject(bmp);
        DeleteDC(dc);
        EndPaint(hwnd, &ps);
    }
    void tick() {
        if (animating && GetTickCount64() - animStart >= 150) {
            animating = false;
            if (game.isSolved()) win();
        }
        if (confettiFrames > 0) {
            --confettiFrames;
            for (auto& p : particles) { p.x += p.vx; p.y += p.vy; p.vy += .12; }
        }
        redraw();
    }
    void key(WPARAM k) {
        if (page != GAME) return;
        if (k == 'H') hint();
        else if (k == VK_SPACE) togglePause();
        else if (k == 'Z' && (GetKeyState(VK_CONTROL) & 0x8000)) undo();
        else {
            int b = game.blank(), n = game.size, r = b / n, c = b % n;
            if (k == VK_UP && r < n - 1) moveTile(b + n);
            else if (k == VK_DOWN && r > 0) moveTile(b - n);
            else if (k == VK_LEFT && c < n - 1) moveTile(b + 1);
            else if (k == VK_RIGHT && c > 0) moveTile(b - 1);
        }
    }
    void click(int x, int y) {
        POINT pt{ x, y };
        for (size_t i = 0; i < buttons.size(); ++i)
            if (PtInRect(&buttons[i].rc, pt)) {
                auto action = buttons[i].action;
                action();
                return;
            }
        if (page != GAME || x < boardX || y < boardY) return;
        int c = int((x - boardX) / cell), r = int((y - boardY) / cell);
        if (r < game.size && c < game.size) moveTile(r * game.size + c);
    }

public:
    LRESULT handle(HWND h, UINT msg, WPARAM wp, LPARAM lp) {
        hwnd = h;
        switch (msg) {
        case WM_CREATE: newGame(false); SetTimer(h, 1, 15, nullptr); return 0;
        case WM_TIMER: tick(); return 0;
        case WM_PAINT: paint(); return 0;
        case WM_ERASEBKGND: return 1;
        case WM_MOUSEMOVE: mouse = { GET_X_LPARAM(lp), GET_Y_LPARAM(lp) }; return 0;
        case WM_LBUTTONDOWN: click(GET_X_LPARAM(lp), GET_Y_LPARAM(lp)); redraw(); return 0;
        case WM_KEYDOWN: key(wp); redraw(); return 0;
        case WM_VICTORY: {
            wstring m = L"Поздравляю! Головоломка решена.\n\nХоды: " +
                std::to_wstring(game.moves) + L"\nВремя: " + timeText(elapsed());
            MessageBoxW(h, m.c_str(), L"Победа!", MB_OK | MB_ICONINFORMATION);
            return 0;
        }
        case WM_GETMINMAXINFO:
            reinterpret_cast<MINMAXINFO*>(lp)->ptMinTrackSize = { 950, 700 };
            return 0;
        case WM_DESTROY: KillTimer(h, 1); PostQuitMessage(0); return 0;
        }
        return DefWindowProcW(h, msg, wp, lp);
    }
};

LRESULT CALLBACK WndProc(HWND h, UINT msg, WPARAM wp, LPARAM lp) {
    static App app;
    return app.handle(h, msg, wp, lp);
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE, PWSTR, int show) {
    WNDCLASSW wc{};
    wc.lpfnWndProc = WndProc;
    wc.hInstance = inst;
    wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
    wc.lpszClassName = L"FifteenPuzzlePro";
    RegisterClassW(&wc);
    HWND h = CreateWindowExW(0, wc.lpszClassName, L"FIFTEEN PUZZLE PRO 6.0",
        WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT, 1180, 820,
        nullptr, nullptr, inst, nullptr);
    ShowWindow(h, show);
    MSG msg;
    while (GetMessageW(&msg, nullptr, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return 0;
}