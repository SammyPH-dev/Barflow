import Sidebar from "../navigation/Sidebar";
import type { PageProps } from "../navigation/pageProps";
import "./BillsPage.css";

export default function BillsPage({ activePage, onNavigate }: PageProps) {
    return (
        <div className="bills-layout">
            <Sidebar activePage={activePage} onNavigate={onNavigate} />
            <main className="bills-page">
                <h2>Bills</h2>
                <p>ToDo</p>
            </main>
        </div>
    );
}
