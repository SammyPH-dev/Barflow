import Sidebar from "../navigation/Sidebar";
import type { PageProps } from "../navigation/pageProps";
import "./DiscountsPage.css";

export default function DiscountsPage({ activePage, onNavigate }: PageProps) {
    return (
        <div className="discounts-layout">
            <Sidebar activePage={activePage} onNavigate={onNavigate} />
            <main className="discounts-page">
                <h2>Discounts</h2>
                <p>ToDo</p>
            </main>
        </div>
    );
}
